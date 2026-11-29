# CampusFest GrowthOS

**Turn growth insights into attendance.** Arick Das · 22164003 · IIT (BHU) Varanasi · Pharmaceutical Engineering and Technology · Associate Product Manager – Growth.

## Quick start

For the Gemini copilot on Windows, extract the ZIP, open PowerShell in the project folder and run `.\gemini.ps1`. Enter your own Google AI Studio key at the masked prompt, open the local address printed by the launcher and select **AI Growth Copilot**. The server discovers a supported model on your account. The steps below also work offline.

1. Extract the entire ZIP into a writable folder. Install Python 3.10 or later with SQLite if needed.
2. Open PowerShell in that folder and run `.\run.ps1`. The launcher locates Python, checks the final attendance control total and starts the server. Open the local address it prints. If PowerShell scripts are restricted, run `python app.py` or `py -3 app.py` in the same folder. The original workbook and prepared database are included.
3. Start on **7 April 2025** to make a pre-event decision. Select **Final results** for the completed event. Choose **Reviewer workflow** in the sidebar for a simplified, keyboard-friendly walkthrough. Use Ctrl+C to stop the server.

The runtime has no third-party Python dependencies. A custom Python location or occupied port can be handled with `.\run.ps1 -Python "C:\Path\To\python.exe" -Port 8502`. On macOS or Linux, use `python3 app.py`. Data stays in the extracted folder. SQLite records survive a normal shutdown and restart. The server binds to the local device. The deliverable is a reproducible local demo with a recorded walkthrough. Publishing or sharing the original data externally was outside the authorized work.

**Start with the [strategy PDF](submission/RISA_Growth_Strategy_Arick_Das.pdf), [product walkthrough](submission/Product_Demo.md) and [editable slides](presentation/editable_source/CampusFest_Growth_Strategy.pptx).** The [slide audit](docs/strategy_audit.md) reconciles the targets, budget, ranks and experiment thresholds to the brief.

## Product decision

Challenge A asks how to maximize people who actually visit a college festival with finite capacity, time and cash. Unique verified external attendees give the team an observable outcome and an experiment endpoint. The second track’s sponsor records include non-cash commitments, which would require a separate collections model. The product focuses on attendance throughout.

Bengaluru is the **proposed** location. The education ministry’s AISHE 2020–21 release lists 1,058 colleges in Bangalore Urban. IISc’s Pravega offers a concrete example of intercollege events around which to recruit club leads. BMRCL’s passenger information can inform route cards once a venue has been chosen. The 20 target campuses and their reachable list sizes are recruitment assumptions. They require explicit commitments. CampusFest 2025 is fictional and its workbook does not identify Bengaluru as its venue. The research register gives the publication context, access date, claims and use of each source. [Bengaluru evidence and assumptions](research/strategy.md)

RISA describes its work as automating oncology operations. The transferable product decision here is tracing a metric through evidence to an accountable action. The assignment’s working domain remains the festival. Company homepage, undated, accessed 30 November 2026 IST. [RISA Labs](https://www.risalabs.ai/)

## What happened in 2025?

Final ledger as of **20 April 2025, end of day IST**. The event ran on 12–13 April. Distinct people and registration records have different keys.

| Historical measure | Result | Interpretation |
|---|---:|---|
| Reported reach / impressions / clicks / sessions | 666,297 / 1,029,015 / 32,070 / 24,645 | Campaign-day activity totals. Cross-channel unique reach is unknown. |
| Identified / engaged external people | 3,625 / 3,500 | Stable person IDs. The additional 125 people arrived without registrations. |
| External registration submissions / registered people | 2,800 / 2,800 | Equal in this workbook. The engine implements separate counts. |
| Confirmed people / cancelled submissions | 2,500 / 183 | Latest eligible state of each registration. Other states remain possible. |
| External visitors on day one / day two / both | 1,430 / 1,345 / 725 | Two-day distinct count is 1,430 + 1,345 − 725 = **2,050**. |
| Registered visitors / eligible walk-ins | 1,925 / 125 | Registered show-up is 1,925 ÷ 2,800 = **68.75%**. |
| Historical target achievement | 93.18% | 2,050 ÷ 2,200, leaving a 150-person gap. |
| Posted debits / credits / net | ₹280,500 / −₹6,500 / **₹274,000** | ₹26,000 remained from the approved ₹300,000. |
| Cost per registered person / verified visitor | ₹97.86 / ₹133.66 | Signed net spend divided by the corresponding population. |

On 15 January at 09:00 IST the source plan targeted 3,200 identified, 2,800 registered and 1,800 visitors with ₹240,000. From 15 March at 09:00 IST those became 3,600, 3,200 and 2,200 with ₹300,000. These are event-level targets. Campaign rows show an unavailable target until someone supplies a labeled sandbox plan. Sales, ticket pricing and contribution margin are absent.

At the 7 April decision point there were 2,673 unique registrants, 2,277 confirmed people, ₹252,900 net spend and zero admissions. The historical run-rate forecast gives 2,008 final visitors, 192 below target. It extends the last 14 days’ registration pace to the final pre-event day, assumes 70% show-up, adds only walk-ins already observed and floors the result at actual attendance. At event close the forecast uses observed attendance. No completed-event show-up rate is injected into earlier snapshots. [Metric definitions and time rules](docs/methodology.md)

## The Bengaluru model

Estimate demand from list access before buying traffic. The base case assumes 20 campus-owned audiences × 800 reachable people each. Additional distribution comes from 30 clubs × 200, 800 crew captains × 5, 20 ambassadors × 250 and 2,000 eligible paid prospects. Students reached through campus and club networks come first. Young professionals and local enthusiasts enter the smaller intent-led audience. Discount the additional 17,000 contacts by 20% for repeats and overlap with the owned lists. The result is **29,600** reachable people. The city's historical college count establishes plausibility of recruiting campuses. It does not supply a market-wide conversion denominator.

| Planning case | Net reach | Registration rate | Registrations | Funded show-up | Walk-ins | Uncapped demand | Admitted forecast |
|---|---:|---:|---:|---:|---:|---:|---:|
| Conservative | 27,050 | 11% | 2,976 | 62% | 40 | 1,885 | 1,885 |
| Base | 29,600 | 12.5% | 3,700 | 72% | 60 | 2,724 | **2,724** |
| Stretch | 29,600 | 14% | 4,144 | 78% | 85 | 3,317 | **3,200** |

Calculate expected registrations before rounding. Multiply by show-up, add distinct walk-ins and apply the two-day inventory cap. Base = 3,700 × 72% + 60 = 2,724. A 68% unactivated base is close to the observed 68.75%; the 4-point population-wide activation lift needs testing. With 1,200 controls and 2,500 eligible, consenting recipients, a 5.92-point treatment difference produces 148 additional arrivals. At the historical confirmed share, that six-point treatment effect would add about 126 before further consent losses. The assumed ceiling of 2,000 admissions per day allows up to 3,200 distinct visitors plus 800 repeat day-visits. The 4,144 stretch RSVPs can exceed this admissions cap. Allocate timed entry, release unused slots to standby and admit within each day’s inventory. Day mix and certified simultaneous occupancy must be verified with a venue. The model assumes the team can limit second-day repeat inventory, compared with 725 two-day visitors among 2,050 historically.

Deploy ₹270,000, hold ₹30,000 in reserve. Base cost is ₹72.97 per registration and ₹99.12 per expected visitor. Against a modeled owned-channel floor of 1,420 arrivals, the 1,304 incremental attendees cost ₹207.06 each. The historical 2,050 belong to a different event and are not added to these channel increments.

| Rank | Bet | Base increment | Spend | Confidence | Score |
|---:|---|---:|---:|---:|---:|
| 1 | Club co-hosts | 408 | ₹70,000 | 75% | 43.7 |
| 2 | Bring your crew | 272 | ₹45,000 | 55% | 33.2 |
| 3 | Arrival reminders | 148 | ₹40,000 | 85% | 31.5 |
| 4 | Campus ambassadors | 340 | ₹80,000 | 65% | 27.6 |
| 5 | High-intent paid | 136 | ₹35,000 | 45% | 17.5 |

Score is additional arrivals × confidence ÷ spend in units of ₹10,000. Clubs earn 408 × .75 ÷ 7 = 43.7. Confidence is a planning judgment. The larger staged ambassador allocation reflects distribution capacity. Release the next tranche only after favorable test evidence. Allocate pre-activation acquisitions by channel and all modeled activation gains to reminders, so a person is credited once. A 20% budget cut uses the reserve, then removes ₹30,000 from paid, giving a forecast of **2,601**. An extra 10 percentage points of overlap brings base attendance down to **2,571**. Above each pilot allocation, marginal response halves. [Assumptions, owners, windows, dependencies, scale/change/stop gates and sensitivity](research/strategy.md)

## Experiments and execution

Pair comparable clubs or campuses and randomize the unit that can influence its peers. Randomize intact crews for referrals, eligible individuals for reminders, and ad eligibility for paid suppression. Log assignment before exposure. Use intention-to-treat verified admissions as the decision outcome. Monitor delivery, registrations per invited person and opt-outs early enough to fix the current campaign. Check allocation, sample and uncertainty before interpreting lift. A crossed decision boundary or failed linkage yields **Insufficient Data**. The experiment tracker persists hypotheses, control/treatment, sample requirements, thresholds, dates, results, provenance, decision and next action. The initial register is empty. Results require an owner to enter observations or explicitly mark a simulation.

Performance rankings describe first-touch cohorts. College Partnerships cost ₹80.52 per attributed historical visitor, Student Referrals ₹69.09 and Paid Social ₹273.53. Those gaps motivate the tests. They cannot estimate what would have happened in the absence of a campaign.

## Product, data and architecture

| Component | Reviewer action | Implementation |
|---|---|---|
| Overview and Campaign intelligence | Set a date, filter campaigns, inspect seven daily totals, sort cost and drill into a cohort | The browser requests the shared snapshot facade in `src/workspace.py`. |
| Growth simulator | Change total budget, individual allocations, response multipliers, rates, overlap, walk-ins or capacity | The API calls `src/strategy.py`. Invalid allocations and probabilities produce validation errors. |
| Campaign management | Create a campaign, edit a plan, assign ownership or record dated traffic and spend | Transactions in `src/ops.py` save changes and audit entries. The checkbox overlays synthetic activity on the matching snapshot. |
| Experiments & tasks | Record an experiment, assign a task, change priority/status, inspect deadlines and filter tasks | Registers represent the team's current work. Overdue flags use the chosen operating date. |
| AI growth copilot | Ask an unfamiliar metric question, compare, follow up, propose and confirm a task | `src/copilot.py` routes to an allowlisted read tool, or previews a validated task. |
| Reviewer workflow | Replay the diagnosis and task loop in a lightweight browser | `/review` uses server-rendered forms and the same service, metrics and persistent records as the full interface. |

The app uses a Python loopback HTTP server, SQLite, browser-native controls and SVG trend lines. This keeps the reviewer’s launch free of package downloads, frontend builds, database services and API keys. A complete local demo mattered more than adopting a particular dashboard framework. Cost metrics and ratios are calculated server-side. The history store opens read-only during normal use; the operational store at `data/local/operations.sqlite` is writable. The historical snapshot cache uses immutable source data; restart after an explicit rebuild. The app reads operational rows afresh on each request. Changes in the simulator are ephemeral and affect only the current scenario.

The original workbook is preserved byte-for-byte. `src/metrics.py` reads the eleven workbook tabs directly from OOXML, checks IDs and types, removes exact retries, rejects conflicts and invalid joins, and atomically builds `data/processed/history.sqlite`. The 26 exact duplicate ledger, history and check-in rows are documented. Genuine repeat engagements and check-ins remain available. The independent raw-Excel reference checks samples without calling the central metric formulas. [Field-by-field dictionary](docs/data_dictionary.md) · [Reconciliation, source hashes and spot checks](docs/data_quality.md) · [Definitions and attribution](docs/methodology.md)

To rebuild the database, stop the app and run `python -m src.metrics ingest` or `.\setup.ps1 -Rebuild`. To inspect a snapshot without the UI, run `python -m src.metrics snapshot 2025-04-20`. To back up operational records, stop the app and copy the local SQLite file. The submission excludes any candidate or QA activity database.

## AI and privacy

### Configure Gemini in Windows PowerShell

1. Open Google AI Studio's API Keys page, select your Gemini project and copy its key. The key must permit the Generative Language API. Use your existing quota. [Google AI Studio](https://aistudio.google.com/apikey)
2. Open PowerShell in the extracted project folder. Run `.\gemini.ps1` and enter the key at the masked prompt. The launcher uses it for that process only. Open the printed local address and select **AI Growth Copilot**. To run offline, use `.\run.ps1` with no key configured, or set `$env:GROWTHOS_PROVIDER = "offline"`.
3. For a new 35-question evaluation, run `.\gemini.ps1 -Verify`. Each fully answered question normally uses two generation requests. The verifier spaces turns 30 seconds apart and stops on quota exhaustion. To retest the originally failed turns and the corrected event-close expectation, run `.\gemini.ps1 -Verify -FailedOnly`. The recheck uses a scratch database, replays necessary conversation steps and writes `data/local/gemini-recheck.json`. The full report and earlier score remain available.

**Gemini live verification.** On 30 November 2026 the original full suite passed **28 of 35** questions end to end on `gemini-3.5-flash-lite`. Five had a valid Gemini plan and a locally calculated answer after explanation validation failed. Two completed both stages and missed an expected result. All **9 original execution controls** passed, including task confirmation and persistence after restart.

After the fixes, the separate **targeted retest passed 7 of 7** with accepted Gemini plans and explanations. It verified the event-close cost of ₹348.57 and ₹292,900 of spend after posting the sandbox invoice. Its **2 invoice controls** passed. Each of the 35 distinct questions now has a passing live record across the two runs. The corrected revision was exercised on the seven targeted questions. The video distinguishes the offline browser session from these two account-backed runs. [Per-question audit and both reports](docs/gemini_verification.md) · [Regression results](docs/test_report.md)

Gemini is the preferred provider when a key is present. The adapter queries the account's model catalog, filters for `generateContent`, and prefers a stable Flash-Lite model followed by Flash. You can pin an account-listed model with `.\gemini.ps1 -Model MODEL_ID`. Model listing establishes a candidate; successful generation establishes usable inference. The implementation uses Python's standard library and the Gemini REST API. Google supports `GEMINI_API_KEY` or `GOOGLE_API_KEY`. The latter takes precedence if both exist. The launcher needs neither a checked-in key nor a local secrets file. [Google key configuration](https://ai.google.dev/gemini-api/docs/api-key) · [Model discovery](https://ai.google.dev/api/models) · [Content generation](https://ai.google.dev/api/generate-content)

Gemini interprets the question and proposes an allowlisted tool, metric, campaigns, dates and ordering. Python validates those choices and queries the same SQLite-backed metrics engine as the dashboard. A second Gemini call receives the computed evidence and returns a short explanation with a supporting quotation. The server checks that quotation and numeric tokens before displaying it alongside the tool result. These checks cannot prove that every paraphrase preserves meaning. Operator names, task descriptions and experiment notes are omitted from the explanation call where feasible. A planning failure uses the offline planner. An explanation failure preserves the local tool result and labels the partial response. Task writes and confirmation remain local. [Copilot details](docs/copilot.md) · [Verification report](docs/test_report.md)

## Verification, limitations and ownership

The final regression passed **157/157** automated tests. The release ZIP passed all 85 file-hash checks and launched from a fresh Windows extraction. The primary browser passed **52** offline checkpoints. A second browser submitted the reviewer forms and recovered the task after a server restart.

Run `python -m pip install -r requirements-dev.txt` only for development and QA. Run `python -m pytest -q tests presentation/test_strategy.py`. Browser verification uses separately installed browser engines and enters real forms against an isolated operations database. See the test report for actual counts, the second regression run, browser evidence, engine limits and tested commands. [Test evidence](docs/test_report.md) · [Requirement traceability](docs/requirements_traceability.md) · [Panel self-assessment](docs/panel_review.md)

Source categories are explicit throughout. Historical data come from the supplied fictional workbook. Calculated metrics use its cutoff and ID rules. External facts establish city context. Audience sizes, lift, overlap, cash allocations and venue throughput are strategy assumptions. Scenarios are forecasts. A sandbox invoice is a simulated record with an audit trail. Run-rate projections are sensitive to recent cadence, and the historical event supplies only one show-up observation. Venue access, distribution partnerships and lift require validation. The product is single-user with local durability. Further work would validate venue capacity, run a preregistered festival pilot and repeat the model evaluation across more independent prompt phrasings.

Codex and its collaborating agents generated the code, copy, design, tests, deck, walkthrough and interview guide. The team reused the supplied workbooks and brief, standard libraries, installed QA tools and official documentation. The editable presentation and interface were built specifically for this assignment. The project used Python/SQLite, HTML/CSS/JavaScript, PowerShell, Git, pytest, Pillow, JavaFX WebKit, Windows browser rendering and PDF tools. A checked-in build script reproduces the deck; the code records its optional tooling. Local screenshots come from the running product. No paid external service was purchased and the account's subscription tier was not inspected. Candidate sign-off and a personal rehearsal remain appropriate before submission.

The brief was read in full, including its rule that a working demo qualifies. The supplied prompt elevates the chatbot and README to required deliverables. The official rubric independently allocates 20% to the chatbot despite using the phrase “Brownie Points.” The package follows the three-page PDF rule. Additional reference material stays in the project files.

