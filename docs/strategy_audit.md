# Strategy and source audit

The proposal seeks **2,724 unique verified external attendees in Bengaluru**, with 3,200 conditional on day-slot inventory. The historical event had 2,050. No Bengaluru venue, distributor, conversion lift or experiment result is verified. The North Star counts each admitted, verified external person once across both days.

## Assignment coverage

| Original brief | Evidence available to the reviewer |
|---|---|
| Page 1, choose a challenge and city, size demand, estimate acquisition costs, set base and stretch | Slide 1 names Arick Das, selects attendee growth and sizes five reachable pools. The source register links the AISHE release, IISc Pravega and BMRCL to three acquisition or accessibility decisions. [Original brief](../data/raw/IIT%20BHU%20-%20RISA%20Labs%20Growth%20APM%20Assignment.pdf) · [Research and source dates](../research/strategy.md) |
| Pages 1–2, five concrete priorities, costs, timing, staffing, dependencies and KPIs | Slide 2 gives mechanisms, ranked budgets, modeled arrivals, confidence, score and pilot comparisons. Slide 3 gives risks and decision rules. The implementation notes detail owners, holdouts, recruitment and contingency. [Three-slide PDF](../submission/RISA_Growth_Strategy_Arick_Das.pdf) · [Strategy workbook in prose](../research/strategy.md) |
| Page 2, adapt to early and final evidence | Slide 3 distinguishes reversible changes based on leading signals from decisions using controlled verified outcomes, sample floors and uncertainty. See the gates below. [Scenario implementation](../src/strategy.py) |
| Pages 2–4, operating product, embedded analyst, delivery and evaluation | The dashboard, persistent actions, data-grounded copilot, access, disclosures and rubric each have their own evidence. The strategy PDF contains exactly the three requested pages. [Full traceability](requirements_traceability.md) · [Product demonstration](../submission/Product_Demo.md) · [Test report](test_report.md) |

## Workbook observations

The historical counts use 20 April 2025 end of day in Asia/Kolkata. The 13 April event close and the 20 April accounting close have different spend. Independent workbook tests read source XML and reconstruct IDs, latest eligible registration state, eligible gate events, marketing credits and target revisions. [Source reconciliation](data_quality.md) · [Independent tests](../tests/test_metrics.py)

| Check | Recalculation |
|---|---|
| Populations and registrations | 3,685 people include 3,625 external people. The workbook has 2,840 submissions including 2,800 external submissions from 2,800 distinct external registrants. Final confirmed external registrations total 2,500. |
| Verified admission | 1,430 unique visitors on 12 April + 1,345 on 13 April − 725 on both days = 2,050. Of these, 1,925 registered and 125 had no eligible registration. Registered show-up is 1,925 / 2,800 = 68.75%. |
| Targets and spend | From 15 March the target was 2,200 external visitors, 3,200 registrations and 3,600 identified external people on an approved INR 300,000. Actual attendance achieved 93.18%. Net spend fell from INR 276,500 at event close to INR 274,000 at ledger close. Final positive spend of INR 280,500 less INR 6,500 of posted credits produces INR 133.66 per attendee. |
| Attributed efficiency | College Partnerships INR 31,000 / 385 = 80.52 per attendee, Student Referrals INR 19,000 / 275 = 69.09, Paid Social INR 93,000 / 340 = 273.53. First-touch attribution is descriptive. These ratios motivate tests. |

## Proposed Bengaluru demand

The official AISHE 2020–21 survey reports **1,058 colleges in Bangalore Urban**. This is a dated count of institutions. Distinct student reach, partner participation, travel convenience and consent are assumptions pending recruitment and venue checks. Digital channels may reach the same person several times. Historical marketing reach supplies no unique citywide denominator. [Source register and audience assumptions](../research/strategy.md)

Assume 20 campus-owned lists × 800 deduplicated people = 16,000 owned. Additional gross contacts are 30 clubs × 200 + 800 captains × 5 + 20 ambassadors × 250 + 2,000 paid prospects = 17,000. Remove 20% of additional contacts for repeats within and across channels and overlap with owned reach. Base unique reach is 16,000 + 17,000 × 0.80 = 29,600. An extra 10 percentage points of overlap costs 17,000 × .10 × .125 × .72 = 153 arrivals. Pilot holdouts need additional recruitment to preserve these treatment footprints. The detailed plan allows 45 clubs, 30 campuses, 1,200 captains and 2,500 paid-eligible prospects.

| Scenario | Reach → expected registrations | Show-up and additional walk-ins | Demand → admitted |
|---|---|---|---|
| Conservative | 16,000 + 17,000 × .65 = 27,050. At 11%, 2,975.5 expected | 62% and 40 | 1,884.81 → 1,885 |
| Base | 29,600 × .125 = 3,700 | 72% and 60 | 2,724 → 2,724, 32.9% above historical attendance |
| Stretch | 29,600 × .14 = 4,144 | 78% and 85 | 3,317.32 → 3,200, 56.1% above history and about 117 potential attendees on standby |

The marketing envelope is INR 300,000, including INR 30,000 reserve. Deployed INR 270,000 / 3,700 = 72.97 per registration, / 2,724 = 99.12 per expected attendee, and / 1,304 = 207.06 per modeled incremental attendee. A one percentage point base show-up change moves attendance by 37. If the budget falls 20%, use the reserve and cut paid from INR 35,000 to 5,000. At unchanged rates the forecast becomes 2,601. These estimates assume donated owned distribution and exclude venue and staff costs.

**Admission constraints.** The base consumes about 3,687 day-visits at the historical repeat share of 725 / 2,050. Two hypothetical daily quotas of 2,000 yield 4,000 day-visits. At historical repeat rates these accommodate about 2,955 distinct people. Supporting 3,200 requires at most 800 return visits, balanced day slots and a functioning standby process. Day preferences, concurrent occupancy and gate throughput require venue validation.

## Investment and pilot decisions

The base counterfactual is 16,000 × .125 × .68 + 60 = 1,420. Acquisition increments use the 20% overlap haircut, 12.5% registration and 68% pre-reminder show-up. Reminders receive the four-point improvement across all 3,700 registered. Scores divide modeled additional attendees × judgmental confidence by spend in units of INR 10,000. The reserve receives no modeled impact.

| Rank | Initiative and base increment | Budget INR | Score calculation | Pilot, scale gate and early correction |
|---|---|---:|---|---|
| 1 | Clubs, 6,000 × .8 × .125 × .68 = 408 | 70,000 | 408 × .75 / 7 = 43.7 | 30 clubs, 15 per arm, two weeks. Scale at +5 verified arrivals per 100 invited. Below 10 registrations per 100 after seven days, review pair matching and revise the slots. |
| 2 | Crew, 4,000 × .8 × .125 × .68 = 272 | 45,000 | 272 × .55 / 4.5 = 33.2 | 800 captains, 400 per arm, ten days. Scale at +0.25 verified peers per captain. Below 0.35 eligible peer registrations per captain after seven days, revise invites and enforce unique identity. |
| 3 | Reminders, 3,700 × .04 = 148 | 40,000 | 148 × .85 / 4 = 31.5 | At least 1,200 opted-in per arm through close. Scale at +6 points in show-up. Pause above 2% opt-outs, shorten the message and adjust timing. |
| 4 | Ambassadors, 5,000 × .8 × .125 × .68 = 340 | 80,000 | 340 × .65 / 8 = 27.6 | 20 paired campuses, 10 per arm, two weeks. Scale at +4 verified arrivals per 100 invited. Below 10 registrations per 100 after seven days, audit source IDs and qualification. |
| 5 | High-intent paid, 2,000 × .8 × .125 × .68 = 136 | 35,000 | 136 × .45 / 3.5 = 17.5 | 2,000 prospects, 20% random suppression, 14 days. Scale at positive lift and incremental CPA ≤ INR 250, change above 250 through 350, stop above 350 or at nonpositive lift. Above INR 175 per new eligible registration after 14 days, narrow targeting. |

Base reconciles to **1,420 + 408 + 272 + 148 + 340 + 136 = 2,724**. Stretch before capacity is **1,697.80 + 483.84 + 322.56 + 248.64 + 403.20 + 161.28 = 3,317.32** in the same order. Cannibalization may reduce these increments even after removing duplicates. Measure treatment-minus-control verified attendance before scaling. At full stretch the gate order and day preferences determine whose demand is deferred.

The first four pilots change at positive lift below their scale gate and stop at nonpositive lift when the evidence supports the decision. Record insufficient data if eligibility or sample fails, or a 95% interval crosses the gate. For reminders the estimated half-width is 1.96 × √[(.68 × .32 + .74 × .26) / 1,200] = 3.62 percentage points. Eligibility matters operationally. With 1,200 control and 2,500 treated, +148 needs a 5.92-point treatment effect. At the historical confirmed share, a six-point treatment effect on about 2,104 treated instead yields 126 incremental attendees. With unequal paid arms, incremental arrivals are treatment arrivals minus four times control arrivals. The base paid estimate of INR 35,000 / 136 = 257.35 lies in the change band. All scale gates, windows and guardrails are proposed choices. No controlled pilot has run.

## Artifact verification

All four original brief pages were read. Each final PDF page was inspected as extracted text and as an image. The three page boxes are each 1,280 × 720 (16:9). The PDF and editable PowerPoint contain the same 38, 64 and 58 text runs on slides 1–3, with typographic normalization for comparison signs. Each PDF image was decoded as JPEG at 2,000 × 1,125. The PPTX contains editable native text and shapes. Native Microsoft PowerPoint rendering was unavailable in this session. [Editable slides](../presentation/editable_source/CampusFest_Growth_Strategy.pptx) · [Final PDF renders](../presentation/rendered/)

`python -m pytest presentation/test_strategy.py tests/test_metrics.py -q` passed **42 tests** (16 strategy and 26 workbook checks). Independent arithmetic reproduced all three scenarios, ranks, sensitivities and allocation totals above. The full user-interface and Gemini regressions are documented separately. [Regression evidence](test_report.md)

| Artifact inspected | SHA-256 |
|---|---|
| Final PDF | `65beac585ca9355278ccc9f624f7367c891f3234f1c94ad030e63c89e36f7193` |
| Editable PowerPoint | `e02f8a5379de6c89ea46d1e6e521926191ffd3c3b36bbf1e5e79b0f55504c578` |
| Original attendee workbook | `d63f3e013e9a823e28ab0a0587703b2ed4344e443ade185606c2ce3427203469` |
