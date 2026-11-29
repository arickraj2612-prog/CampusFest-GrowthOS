"""CampusFest source ingestion and historical metrics. Standard-library Python 3.10+."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import posixpath
import sqlite3
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "history.sqlite"
RAW = ROOT / "data" / "raw" / "Attendee Dataset.xlsx"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OOXML = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
TABLES = {
    "Event": ("event", "event_name"),
    "Targets": ("targets", "effective_at"),
    "Campaigns": ("campaigns", "campaign_id"),
    "Daily Marketing": ("campaign_daily", "activity_id"),
    "People": ("people", "person_id"),
    "Interest and Engagement": ("lead_interactions", "interaction_id"),
    "Registrations": ("registrations", "registration_id"),
    "Registration History": ("registration_history", "history_id"),
    "Check-ins": ("checkins", "event_id"),
}


def read_workbook(path):
    """Read named-sheet relationships, shared/inline strings, sparse cells and typed source values."""
    with zipfile.ZipFile(path) as book:
        wb = ET.fromstring(book.read("xl/workbook.xml"))
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        if (wb.find(OOXML + "workbookPr") is not None
                and wb.find(OOXML + "workbookPr").get("date1904") in ("1", "true")):
            raise ValueError("Unexpected workbook date system")
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            shared = ["".join(e.text or "" for e in item.iter(OOXML + "t"))
                      for item in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        result = {}
        for sheet in wb.iter(OOXML + "sheet"):
            target = rels[sheet.attrib[REL]]
            part = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
            header, rows = {}, []
            for row in ET.fromstring(book.read(part)).iter(OOXML + "row"):
                values = {}
                for cell in row.iter(OOXML + "c"):
                    col = cell.get("r").rstrip("0123456789")
                    value = cell.findtext(OOXML + "v")
                    if cell.get("t") == "s" and value is not None:
                        value = shared[int(value)]
                    elif cell.get("t") == "inlineStr":
                        value = "".join(e.text or "" for e in cell.iter(OOXML + "t"))
                    if value is not None and value != "":
                        values[col] = value
                if not values:
                    continue
                if not header:
                    header = values
                else:
                    rows.append({key: values.get(col) for col, key in header.items()})
            result[sheet.get("name")] = rows
        return result


def normalize(value, kind):
    if value is None:
        return None
    if kind == "number":
        numeric = float(value)
        if not numeric.is_integer():
            raise ValueError(f"Expected whole-number source value: {value}")
        return int(numeric)
    if kind == "boolean":
        if str(value).lower() not in {"1","true","0","false"}:
            raise ValueError(f"Unexpected boolean: {value}")
        return int(str(value).lower() in {"1","true"})
    if kind in {"date", "datetime"}:
        try:
            serial = float(value)
        except ValueError:
            when = dt.datetime.fromisoformat(value)
            if when.tzinfo is not None:
                when = when.astimezone(IST).replace(tzinfo=None)
        else:
            when = dt.datetime(1899, 12, 30) + dt.timedelta(seconds=round(serial * 86400))
        return when.date().isoformat() if kind == "date" else when.isoformat(timespec="seconds") + "+05:30"
    return value


def clean_rows(rows, key, types):
    seen, copies = {}, 0
    for row in rows:
        item = {field: normalize(v, types[field]) for field, v in row.items()}
        identifier = item[key]
        if identifier in (None, ""):
            raise ValueError(f"Missing required source key: {key}")
        if identifier in seen:
            if seen[identifier] != item:
                raise ValueError(f"Conflicting duplicate {key}={identifier}")
            copies += 1
        else:
            seen[identifier] = item
    return list(seen.values()), copies


def _validate_links(conn):
    # A blank optional registration on a walk-in is valid. Missing identity, money,
    # state or timestamps used by a KPI would make that aggregate ambiguous.
    required = {
        "event": ("history_start","history_end","event_starts_at","event_ends_at"),
        "targets": ("effective_at","identified_external_people_goal","registration_goal","unique_external_visitors_goal","marketing_budget_inr"),
        "campaigns": ("created_at","campaign_name"),
        "people": ("person_type","first_seen_at"),
        "campaign_daily": ("activity_date","campaign_id","impressions","clicks","reported_reach","landing_page_sessions","registration_starts","marketing_spend_inr"),
        "lead_interactions": ("occurred_at","person_id","event_type"),
        "registrations": ("registered_at","person_id"),
        "registration_history": ("effective_at","status","registration_id","person_id"),
        "checkins": ("occurred_at","result","verification","person_id"),
    }
    for table, columns in required.items():
        missing = " OR ".join(f"{column} IS NULL" for column in columns)
        if conn.execute(f"SELECT 1 FROM {table} WHERE {missing} LIMIT 1").fetchone():
            raise ValueError(f"Missing measurement field in {table}; consult the workbook field guide")
    for child, field, parent, parentkey in [
        ("people","first_campaign_id","campaigns","campaign_id"),
        ("campaign_daily","campaign_id","campaigns","campaign_id"),
        *((child,"person_id","people","person_id") for child in ("lead_interactions","registrations","registration_history","checkins")),
        *((child,"campaign_id","campaigns","campaign_id") for child in ("lead_interactions","registrations","registration_history","checkins")),
        *((child,"registration_id","registrations","registration_id") for child in ("registration_history","checkins")),
    ]:
        invalid = conn.execute(f"SELECT COUNT(*) FROM {child} c LEFT JOIN {parent} p ON p.{parentkey}=c.{field} WHERE c.{field} IS NOT NULL AND p.{parentkey} IS NULL").fetchone()[0]
        if invalid:
            raise ValueError(f"{invalid} unresolved {child}.{field} links")
    for table in ("registration_history","checkins"):
        mismatch = conn.execute(f"SELECT COUNT(*) FROM {table} c JOIN registrations r USING(registration_id) WHERE c.person_id <> r.person_id").fetchone()[0]
        if mismatch:
            raise ValueError(f"{mismatch} mismatched {table} registration/person links")


def ingest(path=RAW, output=DB):
    path, output = Path(path), Path(output)
    sheets = read_workbook(path)
    guide = defaultdict(dict)
    for row in sheets["Field guide"]:
        guide[row["source_table"].removesuffix(".csv")][row["field"]] = row["data_type"]
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=output.parent, suffix=".sqlite")
    os.close(fd)
    report = {}
    try:
        conn = sqlite3.connect(tmp)
        try:
            for sheet, (table, key) in TABLES.items():
                fields = guide[table]
                if not fields or (sheets[sheet] and set(sheets[sheet][0]) != set(fields)):
                    raise ValueError(f"Schema mismatch for {sheet} against Field guide")
                cleaned, copies = clean_rows(sheets[sheet], key, fields)
                sql_types = {"number":"INTEGER","boolean":"INTEGER"}
                columns = [f'"{k}" {sql_types.get(v,"TEXT")} ' + ("PRIMARY KEY" if k == key else "") for k,v in fields.items()]
                conn.execute(f"CREATE TABLE {table} ({','.join(columns)})")
                placeholders = ",".join("?" for _ in fields)
                conn.executemany(f"INSERT INTO {table} VALUES ({placeholders})", ([r[k] for k in fields] for r in cleaned))
                report[table] = {"source_rows":len(sheets[sheet]),"clean_rows":len(cleaned),"retries_removed":copies}
            _validate_links(conn)
            for table, col in [("campaign_daily","activity_date"),("people","first_seen_at"),("registrations","registered_at"),("registration_history","effective_at"),("checkins","occurred_at")]:
                conn.execute(f"CREATE INDEX idx_{table}_time ON {table} ({col})")
            conn.execute("CREATE TABLE provenance (source_filename TEXT, sha256 TEXT, quality_report TEXT)")
            conn.execute("INSERT INTO provenance VALUES (?,?,?)",(path.name, hashlib.sha256(path.read_bytes()).hexdigest(),json.dumps(report)))
            conn.commit()
        finally:
            conn.close()
        os.replace(tmp, output)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return report


def _dicts(conn, sql, params=()):
    cur = conn.execute(sql, params)
    fields = [d[0] for d in cur.description]
    return [dict(zip(fields, row)) for row in cur]


def _ratio(n, d):
    return n / d if n is not None and d else None


def _day(value):
    return dt.date.fromisoformat(str(value))


def snapshot(conn, as_of, campaign_ids=None):
    """Return an IST end-of-day snapshot. A fixed first-touch source partitions external people."""
    day = _day(as_of)
    cutoff = (day + dt.timedelta(days=1)).isoformat()
    event = _dicts(conn, "SELECT * FROM event")[0]
    event_start = _day(event["event_starts_at"][:10])
    event_end = _day(event["event_ends_at"][:10])
    targets = _dicts(conn,"SELECT * FROM targets WHERE effective_at < ? ORDER BY effective_at DESC LIMIT 1",(cutoff,))
    target = targets[0] if targets else {}
    catalog = _dicts(conn,"SELECT * FROM campaigns WHERE created_at < ? ORDER BY campaign_id",(cutoff,))
    first_touch = {p["person_id"]:p["first_campaign_id"] or "unattributed" for p in _dicts(conn,
        "SELECT person_id,first_campaign_id FROM people WHERE person_type='external' AND first_seen_at < ?",(cutoff,))}
    selected = None if campaign_ids is None else set(campaign_ids)
    def includes(cid):
        return selected is None or cid in selected
    names = {r["campaign_id"]:r["campaign_name"] for r in catalog}
    if "unattributed" in first_touch.values():
        names["unattributed"] = "Unattributed"
    ids = [cid for cid in names if includes(cid)]
    numeric = ("impressions","clicks","reach","sessions","registration_starts","spend","identified","submissions","registrations","confirmed","confirmed_registrations","cancellations","registered_attendees","walkins","attendees","recent_registrations","engagements","engaged_people")
    rows = {cid: dict.fromkeys(numeric,0) | {"campaign_id":cid,"name":names[cid]} for cid in ids}
    for item in catalog:
        if item["campaign_id"] in rows:
            rows[item["campaign_id"]].update(owner=item["owner_name"], objective=item["objective"],
                audience=item["target_audience"], start=item["planned_start_at"][:10], deadline=item["planned_end_at"][:10])
    for cid in first_touch.values():
        if cid in rows:
            rows[cid]["identified"] += 1
    for rec in _dicts(conn, """SELECT campaign_id, SUM(impressions) impressions, SUM(clicks) clicks, SUM(reported_reach) reach,
        SUM(landing_page_sessions) sessions,SUM(registration_starts) registration_starts, SUM(marketing_spend_inr) spend
        FROM campaign_daily WHERE activity_date < ? GROUP BY campaign_id""",(cutoff,)):
        cid = rec.pop("campaign_id")
        if cid in rows:
            rows[cid].update(rec)
    for r in _dicts(conn, """SELECT p.first_campaign_id AS cid,count(*) AS engagements,count(DISTINCT i.person_id) AS engaged_people
        FROM lead_interactions i JOIN people p ON p.person_id=i.person_id
        WHERE p.person_type='external' AND p.first_seen_at < ? AND i.occurred_at < ? GROUP BY p.first_campaign_id""",(cutoff, cutoff)):
        cid = r["cid"] or "unattributed"
        if cid in rows:
            for k in ("engagements","engaged_people"):
                rows[cid][k]=r[k]
    registrations, confirmed = {}, set()
    for r in _dicts(conn,"""WITH h AS (SELECT registration_id,status,ROW_NUMBER() OVER
        (PARTITION BY registration_id ORDER BY effective_at DESC, history_id DESC) AS seq
        FROM registration_history WHERE effective_at < ?)
        SELECT r.person_id,r.registered_at,h.status FROM registrations r LEFT JOIN h ON h.registration_id=r.registration_id AND h.seq=1
        WHERE r.registered_at < ?""",(cutoff,cutoff)):
        person = r["person_id"]
        cid = first_touch.get(person)
        if cid not in rows:
            continue
        rows[cid]["submissions"] += 1
        registrations[person] = min(registrations.get(person,r["registered_at"]),r["registered_at"])
        if r["status"] == "confirmed":
            confirmed.add(person)
            rows[cid]["confirmed_registrations"] += 1
        if r["status"] == "cancelled":
            rows[cid]["cancellations"] += 1
    window_start = (day - dt.timedelta(days=13)).isoformat()
    for person, first in registrations.items():
        row = rows[first_touch[person]]
        row["registrations"] += 1
        row["recent_registrations"] += int(first >= window_start)
        row["confirmed"] += int(person in confirmed)
    for row in rows.values():
        row["daily_attendees"] = 0
    for person, visited_today in conn.execute("""SELECT person_id,MAX(occurred_at>=?) FROM checkins
            WHERE result='admitted' AND verification='verified' AND occurred_at < ? GROUP BY person_id""",(day.isoformat(),cutoff,)):
        cid = first_touch.get(person)
        if cid in rows:
            rows[cid]["attendees"] += 1
            rows[cid]["registered_attendees" if person in registrations else "walkins"] += 1
            rows[cid]["daily_attendees"] += visited_today
    def enrich(row):
        row["attendance_rate"] = _ratio(row["registered_attendees"],row["registrations"])
        row["cost_per_registration"] = _ratio(row["spend"],row["registrations"])
        row["visitors_on_date"] = row["daily_attendees"]
        row["cost_per_attendee"] = None if row.get("campaign_id")=="unattributed" else _ratio(row["spend"],row["attendees"])
        row["registration_rate"] = _ratio(row["registrations"],row["identified"])
        row["confirmation_rate"] = _ratio(row["confirmed"],row["registrations"])
        days_left = max(0, (event_start - day).days - 1)
        projected_regs = row["registrations"] + row["recent_registrations"] / 14 * days_left
        row["forecast"] = (row["attendees"] if day >= event_end else
                           max(row["attendees"],round(projected_regs * .70) + row["walkins"]))
        return row
    for row in rows.values():
        enrich(row)
    total = enrich({k:sum(r[k] for r in rows.values()) for k in (*numeric,"daily_attendees")})
    # Global historical targets belong to the entire event; never assign a fabricated campaign share.
    whole = selected is None
    for key, col in [("budget","marketing_budget_inr"),("attendance_target","unique_external_visitors_goal"),("identified_target","identified_external_people_goal"),("registration_target","registration_goal")]:
        total[key] = target.get(col) if whole else None
    total["remaining_budget"] = total["budget"] - total["spend"] if total["budget"] is not None else None
    total["gap"] = max(0,total["attendance_target"] - total["attendees"]) if total["attendance_target"] is not None else None
    total["achievement"] = _ratio(total["attendees"],total["attendance_target"])
    total["budget_utilization"] = _ratio(total["spend"],total["budget"])
    return {"as_of":day.isoformat(),"overview":total,"campaigns":list(rows.values())}


def trends(conn, as_of, campaign_ids=None):
    """Return cumulative daily counts and signed daily spend. Daily attendee delta means first verified visits."""
    start = _day(conn.execute("SELECT history_start FROM event").fetchone()[0])
    end = _day(as_of)
    output, previous = [], None
    while start <= end:
        record = snapshot(conn,start,campaign_ids)["overview"]
        curr = {k:record[k] for k in ("identified","registrations","confirmed","attendees","spend","forecast")}
        output.append({"date": start.isoformat(), **curr, "daily_attendees":record["daily_attendees"],
                       "daily_first_visits": curr["attendees"] - (previous["attendees"] if previous else 0),
                       **{"daily_"+k: v - (previous[k] if previous else 0) for k,v in curr.items() if k not in ("forecast","attendees")}})
        previous = curr
        start += dt.timedelta(days=1)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["ingest","snapshot"])
    parser.add_argument("argument", nargs="?")
    parser.add_argument("--db",type=Path,default=DB)
    args = parser.parse_args()
    if args.command=="ingest":
        result = ingest(args.argument or RAW,args.db)
    else:
        with sqlite3.connect(args.db) as db:
            result = snapshot(db,args.argument or "2025-04-20")
    print(json.dumps(result,indent=2))

