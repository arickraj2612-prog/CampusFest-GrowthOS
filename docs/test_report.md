# Verification report

30 November 2026 IST, Windows. Python 3.14.0, SQLite 3.50.4, pytest 9.2.0. Tests used temporary working databases. The submitted operations database starts empty.

| Executed check | Result | Evidence |
|---|---|---|
| Data and independent source reconciliation | 26 passed | `tests/test_metrics.py` independently reads workbook records, checks ten cutoff dates, duplicate handling, status changes, identity, target revisions, credits and population eligibility. |
| Operations and copilot | 47 passed | `tests/test_ops_copilot.py` exercises varied metric questions, 34 parameterized prompts, additional follow-ups, source ownership, sandbox changes, cancellation, confirmation, replay, persistence and provider failure. Mocked HTTP tests cover provider plans. |
| Strategy and artifacts | 16 passed | `presentation/test_strategy.py` checks scenario sensitivities, budget rejection, capacity, contribution reconciliation, PDF pages and sizes, slide-one identity and editable slide content. |
| Initial release regression | **89 passed, 0 failed in 14.89 seconds** | Separate final rerun after the follow-up answer and interface fixes. The previous combined run passed 89 in 14.85 seconds. |
| Primary workspace browser | **52 checkpoints passed** | JavaFX WebKit drove DOM controls in all seven sections, including date/filter changes, budget rejection, campaign edits, experimental results, task confirmation and persistence across two processes. Eleven actual screenshots. [Browser transcript](primary_browser.md) |
| Server-rendered reviewer workflow | **Passed** | Windows Forms WebBrowser submitted actual forms at `/review` with a scratch SQLite database. Verified ranking change, signed spend, saved task after restart, insufficient evidence and nine rendered screenshots. |
| Source preservation | **3 of 3 copies matched** | SHA-256 of the copied brief and both source workbooks matched the originals in the downloaded folder. Only the attendee workbook and original brief are distributed in the reviewer ZIP. |
| PDF and editable presentation | **Passed package and PDF checks** | Three 1280 × 720 vector PDF pages, all visually inspected after rendering. Candidate name on slide one. Editable PowerPoint package passed slide XML/text checks. All 160 text runs matched the editable deck. The final rendered JPEGs were decoded and inspected. Desktop PowerPoint playback was unavailable. The optional Windows PDF render helper can exit nonzero during shutdown after writing valid images. [Page-by-page audit and asset hashes](strategy_audit.md) |
| Video | **Full decode passed** | Updated 76.917-second H.264 walkthrough. The final card separately reports the original 28/35 questions and 9/9 local controls, and the 7/7 targeted questions and 2/2 invoice controls. The browser footage is labeled offline. The decoded closing card was visually inspected. |
| Extraction and launcher | **85/85 payload hashes matched. Fresh launch passed.** | `scripts/verify_package.py` extracted the ZIP into a fresh directory, validated both credential-free Gemini reports and their original-source hash linkage, launched the Windows app, checked the 2,050 visitor / ₹274,000 baseline, day-one answer, base scenario, reviewer route and empty operational register. |
| Credential scan | **0 detected** | Scanned all 86 ZIP members (85 payloads and the manifest), 95 Git-tracked working files and 95 index blobs. The visual pass checked 27 tracked images and 77 one-second samples from the demo. No matched text was printed. |

## Gemini verification update

**28/35 strict Gemini passes.** Thirty turns returned an accepted Gemini plan and explanation. Two of those missed an expected answer. Five other turns returned a Gemini plan and a locally computed answer after the explanation failed its grounding check. All 35 were attempted. There were zero fully offline turns. All nine local controls passed, including cancellation, idempotent confirmation and retrieval of the task and invoice after a real application restart. The suite ended with `grounded_answer_mismatch`.

The candidate ran the full suite in local PowerShell against the account-discovered `gemini-3.5-flash-lite` endpoint. The per-question ledger preserves the original verifier verdicts, matched facts, actual model stages and local write controls. The targeted report records the SHA-256 and byte length of its original input. The public copies match the respective local originals byte for byte. The underlying register retains no credentials, prompts beyond the fixed test set or verbatim model output. [Per-question results](gemini_verification.md) · [Machine-readable evidence](gemini_verification.json)

The audit identified three sources of error. An otherwise correct numerical answer could lose its explanation at the grounding check. The revised adapter supplies an effective IST date, offers a source sentence to cite, handles equivalent numeric formatting and keeps the percent sign or unit attached to each quantity. Registered show-up now includes its numerator and denominator. The verifier also used the 20 April cost of ₹337.14 for a question about event close on 13 April. Direct ledger reconciliation gives ₹348.57 at event close and ₹337.14 after the credit. The revised verifier uses the 13 April figure. The original, redacted report cannot establish which amount Gemini supplied on that turn. A separate request for current spend including a recorded sandbox invoice was routed to the scenario tool and missed ₹292,900. Queries about posted entries now exclude the scenario tool from the planning schema. Hypothetical entries remain eligible for scenarios. A regression posts the invoice, inspects the model’s allowed tools, and verifies the live database supplies ₹292,900 to its explanation stage.

The five planning-only turns were day-one visitors (1,430), day-two visitors (1,345), identified people (3,625), registered show-up (68.8% displayed), and the 75% show-up scenario (2,100 projected). All five matched the expected calculated facts. The other two nonpasses concerned event-close acquisition cost and the posted sandbox invoice. The original report measures the earlier revision. In a separate account-backed run from 01:59:58 to 02:03:02 IST, **7/7 targeted turns passed**, with both model stages accepted on every turn. All five numerical explanations passed, `creator_efficiency` matched ₹348.57 and `overlay_spend` used the budget tool and matched ₹292,900. Both separately scheduled invoice controls passed, including retrieval after restart. All 35 distinct questions have passing live evidence across the two runs. The other 28 prompts were not repeated on the revised build. [Targeted evidence](gemini_recheck.json)

Run `.\gemini.ps1 -Verify` for a new full evaluation or `.\gemini.ps1 -Verify -FailedOnly` for the failed or corrected cases and their dependencies. Enter a key at the masked prompt. The recheck saves its original source digest and writes separate evidence to `data/local/gemini-recheck.json`. Mocked tests verify quota failures and invalid responses. The browser checks use offline mode, a scratch operational database and a real process restart.

## Reproduction

From the project root, use the following commands. The named temporary base directory should be new for each pytest run.

```powershell
python -m pip install -r requirements-dev.txt
$qaDirectory = Join-Path $env:TEMP ("growthos-qa-" + [guid]::NewGuid())
python -m pytest -q tests presentation/test_strategy.py --basetemp $qaDirectory
python scripts/browser_qa.py --javafx-home "PATH_TO_JAVA8_WITH_JAVAFX" --javac "PATH_TO_JAVAC"
.\scripts\reviewer_browser.ps1 -Python (Get-Command python).Source -ScreenshotDirectory "$PWD/submission/screenshots/reviewer"
python scripts/package.py
python scripts/verify_package.py
python scripts/audit_secrets.py
.\scripts\audit_visuals.ps1 -FFmpeg "PATH_TO_FFMPEG" -Python (Get-Command python).Source
```

The tested Windows host used its installed Python executable directly because the default WindowsApps alias did not resolve to a working interpreter. The PowerShell launcher detects the installed executable. Pytest's default temp location was restricted, so the tests used an explicitly writable temporary directory. The application itself needs only standard-library Python.

The binary and document audit requires Git, Poppler `pdftotext` and Python 3.11+ with SQLite deserialization. The optional visual pass uses Windows OCR and FFmpeg. The secret scan reads ZIP members, nested Office documents, PDF text, SQLite data, and Git working files and index blobs. It checks credential signatures, credential-bearing file names, authorization literals and available configured key values. An additional Windows OCR pass inspects tracked pictures and one frame per second of the captioned demo. The tools report counts and suppress the inspected content. The audit covers the current submission and tracked tree. Pattern matching and sampled OCR have detection limits.

## Failures investigated and remaining limits

The first primary Chromium automation attempt connected to the debugging endpoint but did not obtain a responsive renderer in the managed desktop. The verified primary suite used the installed JavaFX WebKit browser with software rendering and ordinary browser security settings. A second browser exercised the server-rendered route. The file `scripts/browser_demo.py` is an optional Chrome DevTools harness. It was not counted as a Chrome pass. Production browser/OS coverage beyond those tested remains open.

Early browser testing found that an action follow-up was rejected even though a prior diagnosis supplied its campaign. The planner now handles that follow-up and historical/sandbox campaign ownership; the backend and browser regressions passed. Long task evidence originally obscured a table row; the layout now wraps it. Steps that expect a zero or an unavailable ratio use actual source denominators.

OpenAI and Ollama have mocked protocol and failure coverage. The separate Gemini case ledger provides the account-backed evidence. Public hosting, real festival lift and live venue occupancy were outside this verification.

The final combined regression passed **157 tests in 18.50 seconds**. It includes 22 dual-report evidence tests and two positive/negative controls for the credential detector. The primary WebKit workflow passed **52 checkpoints** and its final suite check. A separate Windows Forms browser exercised the changed-spend, uncertainty and restart workflow successfully. Both browser runs used a temporary operational database in offline mode.

