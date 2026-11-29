"""Regenerate the source dictionary and quality report from the supplied workbooks and SQLite build."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from src.metrics import DB, RAW, ROOT, TABLES, read_workbook, snapshot


def audit():
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    wb = read_workbook(RAW)
    field_guide = wb["Field guide"]
    dictionary = ["# Attendee source dictionary", "",
                  "The field guide in the original workbook supplies the following field names, units and meanings. The importer maps the source filenames to SQLite table names by removing the CSV extension. Source notes and the field guide remain in the unchanged workbook.", ""]
    for sheet, (table, key) in TABLES.items():
        dictionary += [f"## {sheet}", "", f"SQLite table `{table}` uses source key `{key}`.", "", "| Field | Source type | Source meaning |", "|---|---|---|"]
        for f in field_guide:
            if f["source_table"] == table+".csv":
                dictionary.append(f"| `{f['field']}` | {f['data_type']} | {f['meaning']} |")
        dictionary.append("")
    (docs/"data_dictionary.md").write_text("\n".join(dictionary),encoding="utf-8")
    with sqlite3.connect(DB) as conn:
        name, sha, quality=conn.execute("select * from provenance").fetchone()
        if sha != hashlib.sha256(RAW.read_bytes()).hexdigest():
            raise ValueError("Rebuild historical database before generating its report")
        q=json.loads(quality)
        report=["# Source provenance and data quality","",
                "The source is the supplied synthetic CampusFest 2025 attendee workbook. Its event calendar uses 15 January through 20 April 2025. The event ran on 12–13 April. The workbook provides no city.", "",
                "## Original file fingerprints", "", "| File | Bytes | SHA-256 |","|---|---:|---|"]
        for f in sorted(RAW.parent.iterdir()):
            if f.is_file():
                report.append(f"| {f.name} | {f.stat().st_size:,} | `{hashlib.sha256(f.read_bytes()).hexdigest()}` |")
        report+=["","## Ingestion reconciliation","","The reader skips empty formatted rows. Matching stable IDs require matching complete typed records. Any conflict aborts the rebuild before the current historical database is replaced. All nonempty source IDs passed the duplicate check, and all required identity and campaign links resolved. Optional unattributed fields remain NULL.","","| SQLite table | Workbook data rows | Unique source IDs | Exact retries |","|---|---:|---:|---:|"]
        for table, a in q.items():
            report.append(f"| {table} | {a['source_rows']:,} | {a['clean_rows']:,} | {a['retries_removed']:,} |")
        identities=", ".join(f"{count:,} {kind}" for kind,count in conn.execute("SELECT person_type,COUNT(*) FROM people GROUP BY 1"))
        labels=conn.execute("SELECT COUNT(*) FROM (SELECT person_name FROM people GROUP BY 1 HAVING COUNT(*)>1)").fetchone()[0]
        attempts=", ".join(f"{count:,} {result}/{verification}" for result,verification,count in conn.execute("SELECT result,verification,COUNT(*) FROM checkins GROUP BY 1,2"))
        eligible=conn.execute("SELECT COUNT(*) FROM checkins JOIN people USING(person_id) WHERE result='admitted' AND verification='verified' AND person_type='external'").fetchone()[0]
        final=snapshot(conn,"2025-04-20")["overview"]
        d1=snapshot(conn,"2025-04-12")["overview"]
        d2=snapshot(conn,"2025-04-13")["overview"]
        debits,credits,count=conn.execute("SELECT SUM(MAX(0,marketing_spend_inr)),SUM(MIN(0,marketing_spend_inr)),SUM(marketing_spend_inr<0) FROM campaign_daily").fetchone()
        mismatches=conn.execute("SELECT COUNT(*) FROM registrations r JOIN people p USING(person_id) WHERE r.campaign_id IS NOT p.first_campaign_id").fetchone()[0]
        report+=["","## Identity, eligibility and ledger checks","",
                 f"- The person populations are {identities}. There are {labels} shared display names.",
                 f"- The access log contains {attempts}. The {eligible:,} verified, admitted external observations resolve to {final['attendees']:,} distinct visitors.",
                 f"- Day one has {d1['daily_attendees']:,} visitors. Day two has {d2['daily_attendees']:,} visitors, including {d1['daily_attendees']+d2['daily_attendees']-d2['attendees']:,} who visited both days.",
                 f"- The {q['registrations']['clean_rows']:,} total submissions include {final['submissions']:,} external submissions from {final['registrations']:,} external people. The final snapshot has {final['confirmed']:,} confirmed people and {final['cancellations']:,} cancelled external registrations.",
                 f"- Positive postings total INR {debits:,}. The {count} credit entries total INR {abs(credits):,}. Net spend at event close was INR {d2['spend']:,}; the final ledger records INR {final['spend']:,}.",
                 f"- There are {mismatches:,} registration-source/first-campaign mismatches and {final['walkins']:,} verified external people who lack an eligible registration.",
                 "", "## Spot-check snapshots","","All rows use the selected date at end of day in Asia/Kolkata. The forecast column is explicitly modelled. The closing value on or after 13 April is observed attendance.", "",
                 "| Date | Identified | Unique registered | Confirmed people | Cumulative visited | Visited that day | Net INR | Forecast / closing count |","|---|---:|---:|---:|---:|---:|---:|---:|"]
        for day in ("2025-01-15","2025-03-14","2025-03-15","2025-04-05","2025-04-11","2025-04-12","2025-04-13","2025-04-20"):
            m=snapshot(conn,day)["overview"]
            report.append("| "+day+" | "+" | ".join(f"{m[k]:,}" for k in ("identified","registrations","confirmed","attendees","daily_attendees","spend","forecast"))+" |")
    sponsor = next(RAW.parent.glob("Sponsor*.xlsx"),None)
    if sponsor:
        report += ["","## Other supplied material","","The sponsor workbook was inspected to establish scope. It treats reported partnership values as face values, including in-kind support. Its README and field guide distinguish revenue reporting from cash receipts. Challenge A uses the attendee workbook; sponsor outcomes have no effect on its North Star.", "",
                   "| Sponsor worksheet | Rows after header |","|---|---:|"]
        for sheet,rows in read_workbook(sponsor).items():
            report.append(f"| {sheet} | {len(rows):,} |")
    report += ["","The four-page assignment brief was read as text and visually inspected page by page. Pages 1–2 set out the three strategy slides and operating product. Page 3 specifies the grounded chatbot, confirmation, demonstration and source availability. Page 4 specifies submission artifacts and the weighted rubric.", ""]
    (docs/"data_quality.md").write_text("\n".join(report),encoding="utf-8")


if __name__=="__main__":
    audit()

