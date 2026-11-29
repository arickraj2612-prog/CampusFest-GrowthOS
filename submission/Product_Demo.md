# Reviewer walkthrough

**Start with the [captioned walkthrough](CampusFest_GrowthOS_Demo.mp4)**, assembled from browser screenshots captured while driving the local app in deterministic data-query mode. The final card gives the Gemini verification command and shows the original Gemini evaluation and the separate retest of its seven failed questions. To try the workflow, extract the full project, open PowerShell in its root and run `.\run.ps1`. Open the local URL shown in the terminal. The initial snapshot is 7 April 2025 at end of day in Asia/Kolkata.

| Step | What to do | What to verify |
|---:|---|---|
| 1 | Open Overview, all campaigns, sandbox off | 2,673 registered people, 2,277 confirmed, zero admissions and ₹252,900 spend. The run-rate forecast of 2,008 is 192 below the 2,200 attendance goal. |
| 2 | Open Campaign intelligence and sort on cost per registrant, highest first | Creator Partners has 327 registrations from ₹54,900 net spend. |
| 3 | Inspect Creator Partners | ₹54,900 ÷ 327 = ₹167.89 per registrant, displayed rounded in the dashboard. |
| 4 | Open AI growth copilot. Ask “Which campaign has the highest cost per registration?” | Creator Partners. The reply gives the date and source tables. |
| 5 | Ask “Why is it performing poorly?” | Compare the campaign’s 8.6% registrations per landing session with the pooled peers’ 12.1%. This is a ratio across attribution systems and a hypothesis for investigation. |
| 6 | Ask “What action should we take?” | The analyst uses the selected campaign and suggests a controlled test. |
| 7 | Ask “Create a high-priority task to investigate this.” | Inspect the proposed title, owner, supporting evidence and deadline. At preview the task count is unchanged. |
| 8 | Enter “Confirm” | The app saves the task and returns a T- identifier. Use “Cancel” in a separate trial to discard a proposal. |
| 9 | Open Experiments & tasks | Find that identifier, check the owner, evidence and deadline. The historical replay uses the snapshot date to calculate the deadline. |
| 10 | Open Campaign management → Sandbox performance entries. Select Paid Social, 7 April 2025, enter ₹40,000 net spend, leave traffic at zero and describe it as a simulated paid invoice. Save once. | An activity identifier and audit event are created. |
| 11 | On Overview enable Include sandbox activity | Portfolio net spend becomes ₹292,900 and ₹7,100 remains. Historical registered people and attendance stay the same. |
| 12 | Ask the original ranking question again in the copilot with the sandbox on | Paid Social leads the cost ranking at (₹86,400 + ₹40,000) ÷ 678 = **₹186.43**. |
| 13 | Disable sandbox and repeat | Creator Partners is highest again. The original workbook remains available in data/raw. |
| 14 | Ask “What was the weather during the festival?” | The analyst reports insufficient evidence. |
| 15 | Select Final results and open Growth simulator | History shows 2,050 attendees. The separate Bengaluru model gives 2,724 base and a 3,200 capped stretch. Reducing the budget to ₹240,000 gives an overrun until allocations are reduced. Cutting paid to ₹5,000 restores feasibility and gives 2,601. |
| 16 | Stop the server with Ctrl+C, launch it again from the same extracted folder, open the task register | The confirmed task is still saved. The app starts a new conversational session. |

The screenshot sequence uses an isolated database. A fresh submission ZIP starts with empty operational registers. Repeating step 10 creates another signed entry and changes the expected numbers. Use a separate extracted copy for a fresh demonstration or explicitly post a documented reversing credit.

**Alternative demonstration:** select **Reviewer workflow** in the sidebar or open `/review` on the printed local origin. Its Performance, Copilot, Tasks and Activity pages use the same database and query tools. It supports the same ₹40,000 sensitivity without JavaScript. [Primary workspace captures](screenshots/workspace) · [Server-rendered workflow captures](screenshots/reviewer)

## Gemini verification

In PowerShell, open the extracted project folder and run the command below. Follow the launcher's key prompt. Keep the key out of screenshots and submission files.

~~~powershell
.\gemini.ps1 -Verify
~~~

The browser sequence was recorded with the offline data-query analyst. The final card compares two separate account-backed Gemini evaluations. "Fully live" requires both an accepted Gemini plan and an accepted explanation. "Planner only" means Gemini selected the operation and the app returned its grounded local answer. "Local fallback" means neither inference stage was accepted. Evaluation failures can overlap any of these modes. A turn can report the correct number yet fail the strict two-stage check.

The account-backed run finished on **30 November 2026 at 01:54:24 IST** using **gemini-3.5-flash-lite**. It attempted all 35 questions. Thirty turns used both Gemini stages. Five returned a Gemini plan and the grounded local answer after the explanation check rejected the model's text. Zero required a wholly local fallback. Of the 30 two-stage turns, two failed tool or numeric assertions. Overall, **28 of 35 strict turn checks passed**, seven failed, and **all nine execution controls passed**. The evaluator recorded the overall suite as failed.

The live evaluation independently exercised the sandbox change shown in the offline browser recording. For 7 April, Creator Partners initially ranked highest at **INR 167.89 per registration**. After an **INR 40,000** synthetic Paid Social entry, Paid Social ranked highest at **INR 186.43**. Both ranking answers and the dashboard invoice control passed.

A targeted account-backed retest completed on **30 November 2026 at 02:03:02 IST** on the same model. **All seven original failed questions passed**, each with an accepted Gemini plan and explanation. Its **two local execution checks passed**: applying the INR 40,000 sandbox invoice and recovering it after restarting the service. The retest also corrected the expected Creator Partners cost per attendee for the requested 13 April event close to **INR 348.57** (61,000 / 175). The original expectation of INR 337.14 used 20 April spend after credits. A fresh run covering all 35 questions on the updated build would provide additional evidence.

The full-suite verification command writes your new local report to `data/local/gemini-live.json`. To rebuild this submitted video, use Python with Pillow installed and FFmpeg available on PATH. Run `python scripts/build_demo_video.py` from the extracted project root. The renderer reads the packaged offline screenshots and both published JSON reports, verifies the retest's source hash and case IDs, and decodes the video before saving it. [Original evaluation](../docs/gemini_verification.json) and [targeted retest](../docs/gemini_recheck.json).
