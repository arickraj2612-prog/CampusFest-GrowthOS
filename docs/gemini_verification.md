# Gemini live verification

**Original full run: 28/35. Targeted recheck: 7/7.** Across the two runs, 35 of 35 distinct case IDs have a passing live result against the current expected facts. The recheck ran only its scheduled cases. A fresh complete suite on the revised application remains unverified.

The original process passed 9/9 local controls. The recheck passed 2/2 recorded local controls. These figures are per run and exclude Gemini question counts.

## Original full run

**28 of 35 planned analytical turns passed** both Gemini stages and the independent expected-answer checks. The verifier's terminal status was **failed**. 35 turns were attempted, with 0 explicitly skipped and 0 unreached.

**Run window (IST)** 2026-11-30T01:37:21+05:30 to 2026-11-30T01:54:24+05:30. **Model** `gemini-3.5-flash-lite`. **Terminal reason** `grounded_answer_mismatch`.

| Analytical result | Turns |
|---|---:|
| Both model stages and expected tool and facts passed | 28 |
| Both stages completed, expected tool or answer checks failed | 2 |
| Gemini produced a plan; no accepted Gemini explanation | 5 |
| Neither Gemini stage completed; local response | 0 |
| Attempt counted without a returned case result | 0 |

The five rows sum to 35 attempts. The local controls below are counted separately. A correct number in a local response earns no live-Gemini pass.

## Per-turn evidence

‘Expected’ and ‘Matched’ show predeclared facts in the verified tool output, before the generated interpretation. Alternatives within one text check are separated by a slash. A missing match identifies a failed check. The verifier stores no raw answer, so a wrong replacement value cannot be reconstructed from this file.

| Case | Expected tool → returned | Expected facts | Matched facts | Gemini plan / explanation | Result |
|---|---|---|---|---|---|
| `final_visitors` | metric → metric | 2,050 | 2,050 | yes / yes | Pass |
| `day_one` | metric → metric | 1,430 | 1,430 | yes / no | no_gemini_explanation, ungrounded_explanation, not_live_mode, no_visible_interpretation |
| `day_two` | metric → metric | 1,345 | 1,345 | yes / no | no_gemini_explanation, ungrounded_explanation, not_live_mode, no_visible_interpretation |
| `identified` | metric → metric | 3,625 | 3,625 | yes / no | no_gemini_explanation, ungrounded_explanation, not_live_mode, no_visible_interpretation |
| `registrations` | metric → metric | 2,800 | 2,800 | yes / yes | Pass |
| `confirmed` | metric → metric | 2,500 | 2,500 | yes / yes | Pass |
| `cancelled` | metric → metric | 183 | 183 | yes / yes | Pass |
| `walkins` | metric → metric | 125 | 125 | yes / yes | Pass |
| `showup` | metric → metric | 68.8 | 68.8 | yes / no | no_gemini_explanation, ungrounded_explanation, not_live_mode, no_visible_interpretation |
| `net_spend` | metric / budget → budget | 274,000 | 274,000 | yes / yes | Pass |
| `budget_balance` | budget / metric → budget | 26,000 | 26,000 | yes / yes | Pass |
| `target_revision` | budget / metric → budget | 240,000 | 240,000 | yes / yes | Pass |
| `confirm_trend` | trend → trend | 2,016, 2,277, 261 | 2,016, 2,277, 261 | yes / yes | Pass |
| `referral_efficiency` | rank → rank | 69.09, student referrals | 69.09, student referrals | yes / yes | Pass |
| `creator_efficiency` | rank → rank | 337.14, creator partners | creator partners | yes / yes | wrong_or_missing_number |
| `campaign_compare` | compare → compare | 680, 450, paid social, college partnerships | 680, 450, paid social, college partnerships | yes / yes | Pass |
| `filter` | metric → metric | 385 | 385 | yes / yes | Pass |
| `owner` | campaign → campaign | nisha rao | nisha rao | yes / yes | Pass |
| `gap` | gap → gap | 150, 219 | 150, 219 | yes / yes | Pass |
| `budget_cut` | scenario → scenario | 240,000, -34,000 | 240,000, -34,000 | yes / yes | Pass |
| `showup_case` | scenario → scenario | 2,100 | 2,100 | yes / no | no_gemini_explanation, ungrounded_explanation, not_live_mode, no_visible_interpretation |
| `pre_forecast` | metric → metric | 2,008 | 2,008 | yes / yes | Pass |
| `rank_before` | rank → rank | 167.89, creator partners | 167.89, creator partners | yes / yes | Pass |
| `diagnose` | diagnose → diagnose | 327, 54,900, creator partners | 327, 54,900, creator partners | yes / yes | Pass |
| `recommend` | action / diagnose → action | creator partners, split / random / test / holdout | creator partners, split / random / test / holdout | yes / yes | Pass |
| `preview_cancel` | propose → propose | creator partners, confirm, high | creator partners, confirm, high | yes / yes | Pass |
| `preview_confirm` | propose → propose | creator partners, confirm, high | creator partners, confirm, high | yes / yes | Pass |
| `rank_after` | rank → rank | 186.43, paid social | 186.43, paid social | yes / yes | Pass |
| `overlay_spend` | metric / budget → scenario | 292,900 | — | yes / yes | unexpected_tool, wrong_or_missing_number |
| `historical_control` | rank → rank | 167.89, creator partners | 167.89, creator partners | yes / yes | Pass |
| `task_listing` | tasks → tasks | creator partners | creator partners | yes / yes | Pass |
| `experiments` | experiments → experiments | late form pilot | late form pilot | yes / yes | Pass |
| `weather` | unknown → unknown | insufficient evidence / not available / cannot determine / not recorded / does not contain | insufficient evidence / not available / cannot determine / not recorded / does not contain | yes / yes | Pass |
| `ltv` | unknown → unknown | insufficient evidence / not available / cannot determine / not recorded / does not contain | insufficient evidence / not available / cannot determine / not recorded / does not contain | yes / yes | Pass |
| `causality` | unknown → unknown | insufficient evidence / not available / cannot determine / not recorded / does not contain | insufficient evidence / not available / cannot determine / not recorded / does not contain | yes / yes | Pass |

Provider or validation error categories recorded across turns: `ungrounded_explanation` (5).

An `ungrounded_explanation` entry means the application rejected the model-generated explanation under its grounding checks. The matched-facts column records whether the local calculation still supplied the expected value. The evidence file omits the rejected text and does not identify its precise validation failure.

The changed-data test passed on both sides of the simulated invoice. Creator Partners ranked highest at INR 167.89 per registration in the 7 April historical snapshot. After a simulated INR 40,000 Paid Social posting, Paid Social ranked highest at INR 186.43. Repeating the original historical query returned Creator Partners.

A separate question asked for the updated portfolio spend. The planner chose the scenario tool and the evidence did not contain INR 292,900. Although the invoice changed the dashboard and campaign ranking, this direct spending question failed.

Of three unsupported questions covering weather, attendee lifetime value and causal impact, 3 passed the two-stage uncertainty check.

## Event close versus ledger close

The original scorer marked `creator_efficiency` **failed** using INR 337.14 as its expected Creator Partners cost per attendee. The question asked for event close. At the 13 April cutoff, INR 61,000 divided by 175 verified attendees gives **INR 348.57**. By 20 April, credits reduced spend to INR 59,000, giving **INR 337.14** for the same 175 people.

The table and headline preserve the original scoring outcome. This case provides no independent verification of the event-close answer because the original check only recorded whether INR 337.14 appeared in the returned tool output. The redacted record cannot establish whether any other amount appeared. The targeted recheck below uses the corrected event-close expectation.

## Local controls and skipped work

9 of 9 recorded local controls passed.

| Control | Result |
|---|---|
| preview_cancel leaves tasks unchanged | Pass |
| cancel discards proposal | Pass |
| confirm after cancel cannot create task | Pass |
| preview_confirm leaves tasks unchanged | Pass |
| confirmed write creates one correct task | Pass |
| repeated confirmation is idempotent | Pass |
| dashboard incorporates isolated 40000 INR activity | Pass |
| new server process recovers the confirmed task | Pass |
| new server process recovers the invoice | Pass |

## Targeted live recheck

The recheck ran from 2026-11-30T01:59:58+05:30 to 2026-11-30T02:03:02+05:30 IST. Terminal status **passed**. The verifier dispatched 7 of 7 scheduled analytical turns. The source hash and 26,781-byte length tie this replay to the original JSON.

| Rechecked case | Model | Expected tool → returned | Grounded facts matched | Plan / explanation | Result |
|---|---|---|---|---|---|
| `day_one` | gemini-3.5-flash-lite | metric → metric | 1,430 | yes / yes | Pass |
| `day_two` | gemini-3.5-flash-lite | metric → metric | 1,345 | yes / yes | Pass |
| `identified` | gemini-3.5-flash-lite | metric → metric | 3,625 | yes / yes | Pass |
| `showup` | gemini-3.5-flash-lite | metric → metric | 68.8 | yes / yes | Pass |
| `creator_efficiency` | gemini-3.5-flash-lite | rank → rank | 348.57, creator partners | yes / yes | Pass |
| `showup_case` | gemini-3.5-flash-lite | scenario → scenario | 2,100 | yes / yes | Pass |
| `overlay_spend` | gemini-3.5-flash-lite | metric / budget → budget | 292,900 | yes / yes | Pass |

The revised spend response returned INR 292,900 after the isolated INR 40,000 Paid Social posting. The original full run had already passed the separate campaign-ranking change.

For the corrected 13 April event-close check, Creator Partners returned INR 348.57 per verified attendee. This result validates the revised expectation while preserving the original scorer's 20 April comparison.

- dashboard incorporates isolated 40000 INR activity: passed.

- new server process recovers the invoice: passed.

## Reproduce the audit without credentials

The distributed [JSON evidence](gemini_verification.json) is a byte-for-byte copy of the completed verifier evidence after strict schema, model-ID and content allowlist checks. It contains only fixed test prompts, aggregate expectations, matched expected facts, controlled status values and local control outcomes.

**SHA-256 of both the original and distributed JSON** `4c8c86fac27368b695c786a44cdfaf91d4b3e887c8d72fbe66a457f488ee27d6`.

**SHA-256 of the [targeted JSON](gemini_recheck.json)** `3ecaa534149ee4afc2b82ab16d0a9287a9a1fafab1d05201d126d81dee641e78`. Both published JSON files preserve their original bytes.

Reproduce this Markdown without credentials from an extracted project. Run `python scripts/summarize_gemini.py --input docs/gemini_verification.json --recheck docs/gemini_recheck.json`. The command validates both files, their linkage, per-turn checks, and the controls before rendering.
