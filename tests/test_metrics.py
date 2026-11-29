"""Data regressions with an independent raw-workbook reference using native Excel serial dates."""
import datetime as dt
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET

import pytest

from src.metrics import DB, RAW, _validate_links, clean_rows, ingest, normalize, snapshot, trends


@pytest.fixture(scope="module")
def validated_db(tmp_path_factory):
    path=tmp_path_factory.mktemp("history")/"rebuilt.sqlite"
    ingest(RAW,path)
    return path


@pytest.fixture
def db(validated_db):
    conn=sqlite3.connect(validated_db)
    yield conn
    conn.rollback()
    conn.close()


@pytest.fixture(scope="module")
def raw_reference():
    # Read the original sheet order directly. Independent of production importer, SQLite,
    # normalization, window function, date filter, person attribution and aggregate logic.
    tables={}
    with zipfile.ZipFile(RAW) as source:
        string_root=ET.fromstring(source.read("xl/sharedStrings.xml"))
        strings=["".join(s.itertext()) for s in string_root]
        for sn, name in [(4,"targets"),(6,"ledger"),(7,"people"),(9,"registrations"),(10,"history"),(11,"checkins")]:
            root=ET.fromstring(source.read(f"xl/worksheets/sheet{sn}.xml"))
            header={}
            records=[]
            for line in root.findall(".//{*}sheetData/{*}row"):
                vals={}
                for cell in line.findall("{*}c"):
                    v=cell.findtext("{*}v")
                    if v is None: continue
                    col="".join(x for x in cell.attrib["r"] if x.isalpha())
                    vals[col]=strings[int(v)] if cell.get("t")=="s" else v
                if vals:
                    if not header: header=vals
                    else: records.append({v:vals.get(k) for k,v in header.items()})
            tables[name]=records
    return tables


def independent(tables,day):
    cutoff=(dt.date.fromisoformat(day)-dt.date(1899,12,30)).days + 1
    def before(table,field):
        return [r for r in tables[table] if float(r[field]) < cutoff]
    people={r["person_id"] for r in before("people","first_seen_at") if r["person_type"]=="external"}
    regs={r["registration_id"]:r["person_id"] for r in before("registrations","registered_at") if r["person_id"] in people}
    registered=set(regs.values())
    history=sorted(before("history","effective_at"),key=lambda r:(float(r["effective_at"]),r["history_id"]))
    status={h["registration_id"]:h["status"] for h in history}
    confirmed={p for reg,p in regs.items() if status.get(reg)=="confirmed"}
    admissions=[r for r in before("checkins","occurred_at") if r["person_id"] in people and (r["verification"],r["result"])==("verified","admitted")]
    visits={r["person_id"] for r in admissions}
    visitors_today={r["person_id"] for r in admissions if float(r["occurred_at"])>=cutoff-1}
    spend={r["activity_id"]:int(float(r["marketing_spend_inr"])) for r in before("ledger","activity_date")}
    targets=sorted(before("targets","effective_at"),key=lambda r:float(r["effective_at"]))
    return dict(identified=len(people),registrations=len(registered),submissions=len(regs),confirmed=len(confirmed),attendees=len(visits),
                daily_attendees=len(visitors_today),registered_attendees=len(visits&registered),walkins=len(visits-registered),spend=sum(spend.values()),
                cancellations=sum(status.get(reg)=="cancelled" for reg in regs),
                attendance_target=int(float(targets[-1]["unique_external_visitors_goal"])) if targets else None,
                budget=int(float(targets[-1]["marketing_budget_inr"])) if targets else None)


@pytest.mark.parametrize("day",["2025-01-14","2025-01-15","2025-02-05","2025-03-14","2025-03-15","2025-04-05","2025-04-11","2025-04-12","2025-04-13","2025-04-20"])
def test_excel_reference_matches_database(day,raw_reference,db):
    expected=independent(raw_reference,day)
    actual=snapshot(db,day)["overview"]
    assert {k:actual[k] for k in expected}==expected


def test_known_final_baseline(db):
    m=snapshot(db,"2025-04-20")["overview"]
    assert (m["attendees"],m["registered_attendees"],m["walkins"],m["confirmed"],m["registrations"],m["identified"])==(2050,1925,125,2500,2800,3625)
    assert (m["cancellations"],m["reach"],m["sessions"],m["engaged_people"])==(183,666297,24645,3500)
    assert m["attendance_rate"]==.6875 and m["cost_per_attendee"]==pytest.approx(274000/2050)


def test_real_source_retries(raw_reference,db):
    for name,key,table,dropped in [("history","history_id","registration_history",4),("ledger","activity_id","campaign_daily",2),("checkins","event_id","checkins",20)]:
        ids=[r[key] for r in raw_reference[name]]
        assert len(ids)-len(set(ids))==dropped
        assert db.execute(f"select count(*) from {table}").fetchone()[0]==len(set(ids))


def test_conflicting_duplicate_is_rejected():
    with pytest.raises(ValueError,match="Conflicting duplicate id=X"):
        clean_rows([{"id":"X","amount":"10"},{"id":"X","amount":"11"}],"id",{"id":"text","amount":"number"})


def test_required_id_missing():
    with pytest.raises(ValueError,match="Missing required"):
        clean_rows([{"id":None}],"id",{"id":"text"})


def test_names_do_not_join(db):
    assert db.execute("select count(*) from (select person_name from people group by person_name having count(*)>1)").fetchone()[0]==3
    db.execute("update people set person_name='same name'")
    assert snapshot(db,"2025-04-20")["overview"]["attendees"]==2050


def test_eligible_checkins_only(db):
    baseline=snapshot(db,"2025-04-20")["overview"]["attendees"]
    db.execute("delete from checkins where verification<>'verified' or result<>'admitted' or person_id in (select person_id from people where person_type<>'external')")
    assert snapshot(db,"2025-04-20")["overview"]["attendees"]==baseline
    assert db.execute("select count(*) from checkins").fetchone()[0]==3250


def test_two_day_repeat_visitors(db):
    d1=snapshot(db,"2025-04-12")["overview"]
    d2=snapshot(db,"2025-04-13")["overview"]
    assert (d1["daily_attendees"],d2["daily_attendees"],d2["attendees"])==(1430,1345,2050)
    assert d1["daily_attendees"]+d2["daily_attendees"]-d2["attendees"]==725


def test_distinct_registered_people_and_state_versions(db):
    # Duplicate submission under a new legitimate ID, with a cancellation and a later reconfirmation.
    person,reg=db.execute("""select h.person_id,h.registration_id from registration_history h
        join people p using(person_id) where p.person_type='external' and
        (select status from registration_history x where x.registration_id=h.registration_id order by effective_at desc,history_id desc limit 1)='cancelled' limit 1""").fetchone()
    db.execute("insert into registrations(person_id,registration_id,registered_at) values (?,?,?)",(person,"SECOND","2025-04-18T23:59:59+05:30"))
    for history,stamp,state in [("SECOND-1","2025-04-18T23:59:59+05:30","cancelled"),("SECOND-2","2025-04-19T00:00:00+05:30","confirmed")]:
        db.execute("insert into registration_history(person_id,registration_id,effective_at,history_id,status) values(?,?,?,?,?)",(person,"SECOND",stamp,history,state))
    a=snapshot(db,"2025-04-18")["overview"]
    b=snapshot(db,"2025-04-19")["overview"]
    assert a["submissions"]==2801 and b["registrations"]==2800
    assert a["confirmed"]==2500 and b["confirmed"]==2501


def test_posted_credits_only_on_post_date(db):
    pos,neg=db.execute("""select sum(max(0,marketing_spend_inr)),sum(min(0,marketing_spend_inr)) from campaign_daily""").fetchone()
    assert (pos,neg)==(280500,-6500)
    assert snapshot(db,"2025-04-13")["overview"]["spend"]==276500
    assert snapshot(db,"2025-04-20")["overview"]["spend"]==274000


def test_no_later_outcomes_change_earlier_snapshot(db):
    a=snapshot(db,"2025-03-14")
    for table,field in [("checkins","occurred_at"),("registration_history","effective_at"),("campaign_daily","activity_date"),("targets","effective_at"),("registrations","registered_at"),("people","first_seen_at")]:
        db.execute(f"delete from {table} where {field} >= '2025-03-15'")
    assert snapshot(db,"2025-03-14")==a


def test_campaign_sums_and_missing_costs(db):
    s=snapshot(db,"2025-04-20")
    for k in ("identified","registrations","attendees","spend","sessions","engagements"):
        assert sum(r[k] for r in s["campaigns"])==s["overview"][k]
    assert [r["cost_per_attendee"] for r in s["campaigns"] if r["campaign_id"]=="unattributed"]==[None]
    paid=snapshot(db,"2025-04-20",["C02"])["overview"]
    assert (paid["attendees"],paid["spend"],paid["attendance_target"],paid["budget"])==(340,93000,None,None)


def test_empty_selection_and_zero_denominator(db):
    s=snapshot(db,"2025-04-20",[])
    assert s["campaigns"]==[] and s["overview"]["registrations"]==0
    assert s["overview"]["cost_per_registration"] is None
    assert snapshot(db,"2025-04-11")["overview"]["attendance_rate"]==0


def test_invalid_join_and_missing_numeric_fail(db):
    db.execute("update registrations set person_id='absent' where registration_id='R0001'")
    with pytest.raises(ValueError,match="unresolved registrations.person_id"): _validate_links(db)
    db.rollback()
    db.execute("update campaign_daily set marketing_spend_inr=null")
    with pytest.raises(ValueError,match="Missing measurement field in campaign_daily"): _validate_links(db)


def test_ist_midnight():
    assert normalize("2025-04-11T18:30:00+00:00","datetime")=="2025-04-12T00:00:00+05:30"
    assert normalize("2025-04-11T18:29:59+00:00","datetime")=="2025-04-11T23:59:59+05:30"


def test_trends_are_consistent(db):
    data=trends(db,"2025-04-13",["C04"])
    assert data[-1]["attendees"]==385
    assert sum(r["daily_first_visits"] for r in data)==385
    assert sum(r["daily_spend"] for r in data)==data[-1]["spend"]
    assert data[-1]["daily_attendees"]>=data[-1]["daily_first_visits"]


def test_bad_source_keeps_prior_database(tmp_path):
    original=tmp_path/"history.sqlite"
    original.write_bytes(b"unchanged prior output")
    with pytest.raises(zipfile.BadZipFile): ingest(original,original)
    assert original.read_bytes()==b"unchanged prior output"

