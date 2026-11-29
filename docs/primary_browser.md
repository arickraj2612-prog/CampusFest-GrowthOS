# Primary workspace browser regression

Executed on Windows on 30 November 2026 using the installed JavaFX WebKit engine with software rendering. The test launched the actual loopback HTTP service with a fresh temporary operations database. It drove the DOM controls, inspected live text, saved rendered images, terminated the server and browser, and reopened the app against the same operations database.

All 52 checkpoints passed in the final browser run. The final summary line is separate from that count. The dedicated Pytest suite covers the independent workbook, metrics and service assertions.

## Reproduction

Run `python scripts/browser_qa.py --javafx-home PATH_TO_JAVA8_WITH_JAVAFX --javac PATH_TO_JAVAC`. The harness requires the Java 8 JavaFX WebKit runtime and a compatible JDK compiler supporting `--release 8`. These are optional QA dependencies. The app itself uses the installed browser. The browser test saves the actual views under `submission/screenshots/workspace/`.

Run `python scripts/build_demo_video.py --ffmpeg PATH_TO_FFMPEG` with Pillow and an FFmpeg build supporting H.264 to rebuild the published walkthrough. The 76.917-second video shows authentic offline browser captures and two separate sets of account-backed Gemini results on its closing card. The generator uses both published JSON reports and validates their source-hash linkage. The final video passed a full decode and its closing card was visually inspected. It has open captions and no audio.

## Findings resolved before the final run

The first live run exposed a contextual action question answered as unsupported. The corrected conversation retains the focused campaign and gives an experiment and owner. The task table now wraps its long supporting insight. Browser coverage here is desktop WebKit at 1440 × 1000. Chromium-family headless captures were unavailable in this environment.

## Recorded checkpoints

- PASS initial dashboard rendered
- PASS pre-event snapshot
- PASS navigate 1
- PASS sort by cost per registration
- PASS drill-down and trend
- PASS navigate 5
- PASS analyst Which campaign has the highest cost per registration?
- PASS analyst Why is it performing poorly?
- PASS analyst What action should we take?
- PASS analyst Create a high-priority task to investigate this.
- PASS analyst Confirm
- PASS navigate 4
- PASS confirmed task in execution register
- PASS open saved task and inspect supporting evidence
- PASS navigate 3
- PASS activity entry form
- PASS persist simulated marketing invoice
- PASS navigate 0
- PASS sandbox label
- PASS portfolio spend updates by INR 40,000
- PASS navigate 5
- PASS analyst Which campaign has the highest cost per registration?
- PASS analyst What was the weather during the festival?
- PASS navigate 0
- PASS final metric after date change
- PASS empty campaign filter
- PASS restore full scope
- PASS navigate 2
- PASS Bengaluru base
- PASS Bengaluru stretch and capacity
- PASS budget validation
- PASS navigate 6
- PASS methodology view
- PASS navigate 3
- PASS saved record Browser campus pilot
- PASS campaign editing
- PASS saved record Campus pilot revised
- PASS historical campaign planning override
- PASS saved record Paid Social local plan
- PASS navigate 4
- PASS saved record Confirm club owner
- PASS manual task editing
- PASS saved record Club owner confirmed
- PASS completed task filter
- PASS experiment editor
- PASS saved record Shorter sign-up improves arrival rate
- PASS experiment editing
- PASS saved record Illustrative 48% versus 54%
- PASS experiment provenance and decision
- PASS fresh browser after real process restart
- PASS navigate 4
- PASS task persisted across restart
- PASS primary WebKit browser workflow
