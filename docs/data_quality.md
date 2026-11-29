# Source provenance and data quality

The source is the supplied synthetic CampusFest 2025 attendee workbook. Its event calendar uses 15 January through 20 April 2025. The event ran on 12–13 April. The workbook provides no city.

## Original file fingerprints

| File | Bytes | SHA-256 |
|---|---:|---|
| Attendee Dataset.xlsx | 1,553,807 | `d63f3e013e9a823e28ab0a0587703b2ed4344e443ade185606c2ce3427203469` |
| IIT BHU - RISA Labs Growth APM Assignment.pdf | 150,848 | `cc271d3cddbc292a2e05e11210307b3b00b2294de1673a1c4c2d024f8053d996` |
| Sponsor Dataset (1).xlsx | 209,569 | `12e3db14a56dacb3741b2bc67eeff3e74aff7c9fac0fcf7194800d195608b080` |

## Ingestion reconciliation

The reader skips empty formatted rows. Matching stable IDs require matching complete typed records. Any conflict aborts the rebuild before the current historical database is replaced. All nonempty source IDs passed the duplicate check, and all required identity and campaign links resolved. Optional unattributed fields remain NULL.

| SQLite table | Workbook data rows | Unique source IDs | Exact retries |
|---|---:|---:|---:|
| event | 1 | 1 | 0 |
| targets | 2 | 2 | 0 |
| campaigns | 7 | 7 | 0 |
| campaign_daily | 483 | 481 | 2 |
| people | 3,685 | 3,685 | 0 |
| lead_interactions | 11,650 | 11,650 | 0 |
| registrations | 2,840 | 2,840 | 0 |
| registration_history | 5,911 | 5,907 | 4 |
| checkins | 3,390 | 3,370 | 20 |

## Identity, eligibility and ledger checks

- The person populations are 3,625 external, 40 internal, 10 staff, 10 test. There are 3 shared display names.
- The access log contains 3,290 admitted/verified, 50 denied/verified, 30 pending/unverified. The 3,250 verified, admitted external observations resolve to 2,050 distinct visitors.
- Day one has 1,430 visitors. Day two has 1,345 visitors, including 725 who visited both days.
- The 2,840 total submissions include 2,800 external submissions from 2,800 external people. The final snapshot has 2,500 confirmed people and 183 cancelled external registrations.
- Positive postings total INR 280,500. The 4 credit entries total INR 6,500. Net spend at event close was INR 276,500; the final ledger records INR 274,000.
- There are 0 registration-source/first-campaign mismatches and 125 verified external people who lack an eligible registration.

## Spot-check snapshots

All rows use the selected date at end of day in Asia/Kolkata. The forecast column is explicitly modelled. The closing value on or after 13 April is observed attendance.

| Date | Identified | Unique registered | Confirmed people | Cumulative visited | Visited that day | Net INR | Forecast / closing count |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-01-15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2025-03-14 | 2,329 | 1,506 | 1,255 | 0 | 0 | 189,575 | 1,603 |
| 2025-03-15 | 2,393 | 1,562 | 1,279 | 0 | 0 | 189,575 | 1,658 |
| 2025-04-05 | 3,466 | 2,581 | 2,192 | 0 | 0 | 252,900 | 2,014 |
| 2025-04-11 | 3,500 | 2,800 | 2,500 | 0 | 0 | 276,500 | 1,960 |
| 2025-04-12 | 3,580 | 2,800 | 2,500 | 1,430 | 1,430 | 276,500 | 2,040 |
| 2025-04-13 | 3,625 | 2,800 | 2,500 | 2,050 | 1,345 | 276,500 | 2,050 |
| 2025-04-20 | 3,625 | 2,800 | 2,500 | 2,050 | 0 | 274,000 | 2,050 |

## Other supplied material

The sponsor workbook was inspected to establish scope. It treats reported partnership values as face values, including in-kind support. Its README and field guide distinguish revenue reporting from cash receipts. Challenge A uses the attendee workbook; sponsor outcomes have no effect on its North Star.

| Sponsor worksheet | Rows after header |
|---|---:|
| Read me | 8 |
| Field guide | 87 |
| Event | 1 |
| Targets | 2 |
| Brands | 180 |
| Sponsor contacts | 270 |
| Sponsor campaigns | 6 |
| Sponsor interactions | 953 |
| Brand qualification | 434 |
| Partner opportunities | 58 |
| Opportunity history | 230 |
| Sponsor activations | 3 |

The four-page assignment brief was read as text and visually inspected page by page. Pages 1–2 set out the three strategy slides and operating product. Page 3 specifies the grounded chatbot, confirmation, demonstration and source availability. Page 4 specifies submission artifacts and the weighted rubric.
