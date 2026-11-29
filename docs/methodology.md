# How to read a CampusFest snapshot

## What the source can measure

CampusFest 2025 is a fictional two-day event. Its workbook records acquisition, identified interactions, registration states and admission attempts. The event opened at 10:00 IST on 12 April and closed at 20:00 IST on 13 April 2025. The reporting period continues through 20 April, which matters for vendor credits. Bengaluru is the location proposed for the next edition.

| Measure | Unit and calculation |
|---|---|
| Impressions, clicks, sessions and form starts | Sum each anonymous platform count across eligible deduplicated daily activity rows. Repeated activity is expected. |
| Reported reach | Sum the platform’s daily campaign reach. A person can appear on multiple days and campaigns. Cross-platform unique reach is unknown. |
| Identified people | Distinct external person IDs whose first-seen time falls within the snapshot. Includes subsequently identified walk-ins. |
| Engaged people and actions | Distinct external people with an observed identified interaction, and total eligible interaction IDs. Repeated actions by one person remain valid. |
| Registration submissions | Count distinct eligible registration IDs for external people. The workbook has 2,800 external submissions and 40 internal submissions. |
| Unique registrations | Distinct external people with at least one eligible submission, including later cancellations. |
| Confirmed registrations and confirmed people | For each submission select the latest eligible full state. Count qualifying registration IDs and distinct people separately. A person with two confirmed registrations contributes one confirmed person. |
| Cancellations | Count registration IDs whose latest eligible state is cancelled. A later reconfirmation changes this count. |
| Unique verified external attendees | Distinct external person IDs with at least one admitted and verified check-in up through the selected date. Both scanner and manual admissions qualify. |
| Registered attendees | Intersection of eligible registered people and eligible verified visitors at the selected cutoff. |
| Walk-ins | Remaining verified external visitors without an eligible registration. A missing campaign alone does not establish a walk-in. |
| Visitors on selected day | Distinct eligible people admitted on that date, including returning visitors. |
| First visits on selected day | Change in the cumulative distinct attendance count from the previous day. |
| Registration show-up | Registered attendees divided by unique external registered people. Walk-ins are outside both the numerator and denominator. |
| Acquisition costs | Signed net posted spend divided by distinct external registered people or distinct verified external visitors, as labelled. At event level the latter includes walk-ins. Attributed costs measure average reported efficiency. |
| Target achievement and gap | Actual attendees divided by the effective attendance goal, and max(0, goal minus attendees). |
| Budget and remaining balance | Most recent approved historical plan, minus cumulative signed net marketing spend to get remaining INR. |
| Missing ratios | Return null for a zero or unknown denominator. Display as unavailable. A pre-event zero attendance count is an observation about timing. |
| Net spend | Sum whole-INR debit and credit entries once per activity ID on actual posting date. Negative daily net entries are valid. |
| Forecast | Before close, an explicit run-rate assumption based on information available at the cutoff. On or after close, observed cumulative attendance. |

## Identity, timing and attribution

All 11 source tabs were inspected. The importer reads actual workbook relationships, sparse cells, materialized values and the supplied type declarations. It converts Excel date serials using the workbook’s 1900 calendar and localizes the resulting wall-clock times in Asia/Kolkata. All source datetimes are stored as ISO text with the same +05:30 offset. A snapshot uses a strict upper bound at 00:00 at the start of the following local day. This includes events at 23:59:59 on the day chosen. Planned future deadlines may appear as plans. Marketing postings, people, registration submissions, status versions and check-ins are included only after their corresponding date or time.

Registration status is selected by registration ID, ordered by effective timestamp descending with history ID as a deterministic tie-break. Eligibility joins to person ID. Distinct event, activity, history, registration and person IDs retain distinct meanings. The importer rejects conflicting duplicates, missing required measurement fields, unresolved foreign keys and mismatched registration/person links. An atomic temporary SQLite build protects the prior output if validation fails. The source spreadsheet stays unchanged.

Person-level campaign metrics use the fixed first campaign assigned to each external person. This produces mutually exclusive campaign cohorts across interest, registration and attendance. The supplied registration-source campaign agrees with first campaign for every registration. An interaction's campaign can be a later touch. Marketing spend and anonymous observations go to the campaign ID in the marketing ledger. An explicit unattributed cohort contains people without a campaign. Its actual paid acquisition cost is unknown. Attributed show-up and cost differences may reflect audience, selection or execution; incremental impact requires a control.

The discount or lift associated with one user seeing multiple platforms cannot be calculated from anonymous reach. A ranked campaign report can compare observed costs and propose an experiment. It cannot recover the counterfactual result for the same audience without that campaign.

## The target actually in force

| Effective at (IST) | Identified external | Registered external | Verified external | Approved marketing INR |
|---|---:|---:|---:|---:|
| 15 Jan 2025, 09:00 | 3,200 | 2,800 | 1,800 | 240,000 |
| 15 Mar 2025, 09:00 | 3,600 | 3,200 | 2,200 | 300,000 |

Both versions are complete event-level plans from the Targets worksheet. The historical source supplies no campaign-specific target or approved campaign budget. When filtering to a subset of campaigns, historical target and budget fields stay unassigned. Proposed allocations belong to the planning workspace.

## Reconstruct the final result

Three calculations explain the gap at 20 April 2025.

1. 2,800 unique external registrants included 1,925 eventual visitors. Show-up = 1,925 / 2,800 = **68.75%**. The final confirmed-person count was 2,500, a different population.
2. 1,925 registered attendees + 125 unregistered attendees = **2,050 unique visitors**. Dividing by the effective goal of 2,200 gives 93.18%, a shortfall of 150. Day one plus day two less people seen on both gives the same result: 1,430 + 1,345 − 725 = 2,050.
3. INR 280,500 debits − INR 6,500 credits = **INR 274,000 net spend**. At 2,800 registrations this is INR 97.86 per registration. At 2,050 attendees it is INR 133.66 per attendee. Against the INR 300,000 approved limit, that leaves INR 26,000.

The anonymous funnel reports 1,029,015 impressions, 666,297 summed reach units, 32,070 clicks, 24,645 sessions and 5,548 form starts. The identified records then show 3,625 external people at closure, 3,500 of them with identified interaction records. Cross-stage ratios between anonymous activity and the identified funnel are descriptive proxies.

## Historical forecast worked example

The day-level forecast assumes a 70% registration show-up rate and uses the trailing 14 calendar days of first-time registrations. For days remaining before the event opens, projected new registrants = registrations in that window ÷ 14 × remaining pre-event days. The model adds observed walk-ins and floors the result at observed attendance. It assumes no new event-day registrations and makes no advance estimate for walk-ins. The rate is a declared planning prior. It is never fitted to later check-ins in an earlier snapshot. Early forecasts can understate growth during campaign ramp-up.

At the 5 April cutoff, 2,581 people had registered. There were six remaining pre-event days (6–11 April). The model returns **2,014 projected visitors**. At the 11 April cutoff, all 2,800 had registered, and 2,800 × 70% gives **1,960 projected visitors**. Once the event had closed on 13 April, the count was **2,050 actual visitors**. The Bengaluru scenario is a separate forward-looking budget and capacity model.

## Reproduce and independently challenge the figures

From the repository root, run `python -m src.metrics ingest`, then `python -m src.metrics snapshot 2025-04-20`. The latter prints both the portfolio totals and campaign rows. Run `python -m data.audit` to regenerate the dictionary and quality report. Run `python -m pytest tests/test_metrics.py -q` to rebuild the database from the original workbook and compare ten snapshots with a separate raw-XML calculation using native Excel serial dates, Python sets and an independently implemented latest-state rule.

For an independent SQL cross-check on the cleaned database:

```sql
SELECT COUNT(DISTINCT c.person_id) AS unique_verified_external
FROM checkins AS c
JOIN people AS p ON p.person_id = c.person_id
WHERE p.person_type = 'external'
  AND c.result = 'admitted' AND c.verification = 'verified'
  AND p.first_seen_at < '2025-04-21'
  AND c.occurred_at < '2025-04-21';
```

The exact file hashes, row-level retry counts, historical snapshots and sponsor-workbook inventory are in [the quality report](data_quality.md). Field-by-field source descriptions are in [the data dictionary](data_dictionary.md).

