# Hiring-panel self-assessment

**87/100** is our self-assessment against the six weights on page 4 of the brief. The targeted live retest raises embedded AI utility from 17 to **18/20**. The other categories retain their previous scores.

| Evaluation area | Score | Evidence a reviewer can reproduce | Why points remain available |
|---|---:|---|---|
| Ambition and quantitative reasoning | 17/20 | Reconstruct 2,050 historical visitors from 1,925 registered arrivals plus 125 walk-ins. The proposed funnel reaches 2,724 base and caps stretch at 3,200. At the historical repeat-visit share, 4,000 daily entries support only about 2,955 two-day people. | The city research supports recruitment opportunities. The number of opted-in reachable people, conversion from that reach, and available venue inventory still require commitments. |
| Creative ideas, prioritization and tradeoffs | 17/20 | Five scored initiatives each have owners and budgets. Confidence-weighted arrivals per INR 10,000 rank club co-hosts above paid placements. The five increments add to 1,304, with INR 30,000 held in reserve. A 20% budget cut yields 2,601 modeled visitors. | Confidence weights and channel overlap are planning judgments. A 20% overlap deduction cannot capture every interaction, and historical first touch cannot establish incrementality. |
| Experimentation and adaptability | 13/15 | Each initiative specifies a control or suppression design, feasibility floor, window, early signal, outcome, thresholds and corrective action. The plan distinguishes preregistration signals from final gate scans. It includes uncertainty, opt-out and interference guardrails. | Club/campus clusters are few. The team needs intracluster variance, contamination estimates and confirmed consent to determine sample power. No planned experiment has a real measured effect yet. |
| Dashboard and management functionality | 18/20 | Ten reference snapshots, persistent tasks/campaigns, an audited signed-cost overlay and pre-event versus closed-event inspection. The reviewer route demonstrates a cost ranking change and surviving task after restart. The simulator automatically caps attendance and rejects an overcommitted budget. | The local tool supports a single operating workspace. The source provides event-level historical budgets and goals only. Future plan targets or historical channel efficiency cannot resolve absent campaign-level approvals. |
| Embedded AI chatbot utility | **18/20** | The original live run passed 28/35 with 9/9 controls. The corrected run passed the seven targeted questions with 2/2 invoice controls. All 35 questions have a passing record across the two runs. | The revised build has seven targeted live observations. Broader paraphrase coverage and additional independent decision-making conversations would support a higher score. |
| Ownership and communication | 4/5 | Three slides, named candidate, source dictionary, independent arithmetic, auditable assumptions, reproducible project and interview notes. Source records, planning assumptions and simulated operational activity have distinct meanings throughout. | Local reproduction takes more reviewer effort than a verified public URL. Candidate still needs to practice the rationale and personally handle submission. |

## Gemini reassessment

The brief gives one 20-point weight for the chatbot. We divided it into five equal parts for this internal assessment. [Original brief, pp. 3–4](../data/raw/IIT%20BHU%20-%20RISA%20Labs%20Growth%20APM%20Assignment.pdf) · [Account-backed evidence](gemini_verification.md)

| Criterion | Score | What the reviewer can verify |
|---|---:|---|
| Ground answers in current data | 4/4 | A ₹40,000 invoice moved the highest registration cost from Creator Partners at ₹167.89 to Paid Social at ₹186.43. The retest used the budget tool to report ₹292,900 in updated spend and recovered the invoice after restarting the app. |
| Reliable calculations | 3/4 | Across both runs, the assistant answered daily attendance, the 261-person registration change, the ₹34,000 budget deficit, registered show-up and the 2,100-person scenario. The recheck matched Creator Partners’ corrected 13 April cost of ₹348.57. Only the seven originally missed questions were replayed against the revised build. |
| Useful diagnosis and recommendations | 3/4 | Gemini followed the ranked campaign into a funnel diagnosis using 327 registrations and ₹54,900 of spend, then proposed a controlled landing-page test. The evaluation covers one multi-turn investigation and cannot establish the causal effect of the recommendation. |
| Execution support | 4/4 | Both task previews passed. Nine local control checks passed, including no write on preview, cancellation, idempotent confirmation and recovery of the saved task and invoice after restart. |
| Handling uncertainty | 4/4 | All three live questions about weather, attendee lifetime value and causal impact produced an explicit insufficient-evidence answer. Local policy constrains explanations where sources cannot answer. |

This score preserves the first run’s failed verdict and credits the separate targeted pass. The 28 previously successful prompts were outside the scope of the second run. The controlled live suite assesses a single account, model and fictional festival.

## Adversarial checks

| Reviewer challenge | Observable result |
|---|---|
| Sum both festival days | 1,430 + 1,345 = 2,775 daily visits. Remove the 725 repeat visitors to recover 2,050 unique external people. |
| Treat every scan as an attendee | The eligibility test excludes internal people, failed or unverified attempts, and repeated person IDs. Distinct verified admissions determine the KPI. |
| Leak final registration statuses into a pre-event snapshot | Latest eligible full-state versions produce 2,016 confirmed people on 1 April and 2,277 on 7 April. The independent workbook reference tests earlier snapshots. |
| Treat all marketing ledger entries as positive spend | INR 280,500 debits less INR 6,500 credits gives INR 274,000 net. A date before credit posting cannot include that credit. |
| Ask who had the highest cost per attendee before gates opened | The ratio has no eligible denominator. Rank by cost per registration for that pre-event decision. |
| Change a campaign's April spend | A dated synthetic debit in the sandbox can make Paid Social more expensive per registration than Creator Partners. The dashboard and copilot read the same updated projection. Turning off sandbox restores the observed ledger. |
| Request a task, then cancel, switch scope or confirm twice | A cancel or scope change clears the proposal. Replaying an already confirmed proposal returns the same task ID. The committed task survives reopening its SQLite file. |
| Reduce the budget without changing allocations | The simulator reports an overrun. Releasing the reserve and trimming paid to INR 5,000 yields a feasible forecast of 2,601. |
| Ask for the weather, attendee LTV or an exact causal effect | The copilot acknowledges insufficient evidence. A future randomized holdout can measure a specific intervention. |
| Interrupt the provider | Mocked quota, network and access failures returned the labeled deterministic answer. In the account-backed run, rejected explanations returned the verified local calculation under a distinct planning-only label. |

The independent [test report](test_report.md) documents regression, browser and extracted-package checks. The [requirements matrix](requirements_traceability.md) maps the assignment to the implementation.

For interview preparation, first reproduce the two-day attendance and show-up denominators, then defend how channel contributions relate to the scenario floor. Rehearse the budget-cut and changed-ledger workflows and explain what happens without a configured LLM.

