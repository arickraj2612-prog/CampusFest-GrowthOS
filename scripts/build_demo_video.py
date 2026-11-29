"""Build the captioned H.264 demo from recorded browser screenshots and optional Gemini verification evidence."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SCENES = [
    ("01-overview", 5, "7 April, before the gates open", "Attendance is still zero. Use registrations, spend and the forecast to make a decision."),
    ("02-campaign-comparison", 5, "Find the costliest source of registrations", "Sort the campaign table, then inspect the Creator Partners funnel."),
    ("03-copilot-diagnosis", 7, "Ask the offline analyst why", "The query finds 327 registrations against INR 54,900 of spend and compares the campaign with peers."),
    ("04-task-preview", 7, "Turn the diagnosis into an action", "The analyst proposes an owner and deadline. Confirmation is required before saving."),
    ("05-saved-task", 5, "Inspect the saved task", "The execution register retains the campaign, owner, supporting evidence and expected impact."),
    ("06-updated-budget", 5, "Add a dated INR 40,000 Paid Social sandbox invoice", "The portfolio now shows INR 292,900 spent. The original workbook stays intact."),
    ("07-updated-ranking", 6, "Ask the original question again", "Paid Social now ranks highest at INR 186.43 per registration. The response cites the selected date."),
    ("08-unknown-question", 5, "Check where the evidence ends", "The offline analyst reports that the dataset cannot answer a question about festival weather."),
    ("09-final-attendance", 5, "Review the closed event", "The North Star reaches 2,050 distinct external visitors against a target of 2,200."),
    ("10-growth-simulator", 5, "Evaluate the next Bengaluru edition", "The stretch scenario reaches the assumed two-day inventory limit of 3,200 visitors."),
    ("11-persistence", 5, "Restart the app and browser", "The original Creator Partners task remains available in the local SQLite-backed register."),
]


def font(size, bold=False, mono=False):
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    linux = Path("/usr/share/fonts/truetype/dejavu")
    candidates = [
        windows / ("consola.ttf" if mono else "segoeuib.ttf" if bold else "segoeui.ttf"),
        linux / ("DejaVuSansMono.ttf" if mono else "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ]
    for item in candidates:
        if item.is_file():
            return ImageFont.truetype(str(item), size)
    return ImageFont.load_default(size=size)


def summarize_evidence(result):
    """Summarize terminal evaluator facts. Inference stages and assertion outcomes overlap."""
    if not isinstance(result, dict) or result.get("provider") != "gemini":
        raise ValueError("Expected a Gemini verification report.")
    status = result.get("status")
    if status == "running":
        raise ValueError("The Gemini verification is still running. Render after its terminal report.")
    if status not in {"passed", "failed", "blocked"} or not result.get("finished_utc"):
        raise ValueError("Gemini verification has no terminal timestamp or recognized terminal status.")

    required, attempted = result.get("required_live"), result.get("attempted_live")
    cases, controls = result.get("cases"), result.get("control_checks")
    if (type(required) is not int or required < 1 or type(attempted) is not int
            or not isinstance(cases, list) or not len(cases) <= attempted <= required
            or not isinstance(controls, list)):
        raise ValueError("The evaluator's case totals are inconsistent.")
    for case in cases:
        if (not isinstance(case, dict) or not isinstance(case.get("issues"), list)
                or any(type(case.get(key)) is not bool for key in ("planned", "explained", "passed"))):
            raise ValueError("A Gemini case is missing its inference or assertion flags.")
    if any(not isinstance(c,dict) or type(c.get("passed")) is not bool for c in controls):
        raise ValueError("A control check is missing its verdict.")
    passed = sum(c["passed"] for c in cases)
    if result.get("passed_live") != passed:
        raise ValueError("The reported pass count disagrees with the individual cases.")
    both = sum(c["planned"] and c["explained"] for c in cases)
    plan_only = sum(c["planned"] and not c["explained"] for c in cases)
    offline = sum(not c["planned"] and not c["explained"] for c in cases)
    explanation_only = len(cases) - both - plan_only - offline
    controls_ok = sum(c["passed"] for c in controls)
    if status == "passed" and not (
        both == passed == attempted == required and controls and controls_ok == len(controls)
        and not result.get("skipped")
    ):
        raise ValueError("A passing label requires every analytic turn and control to pass.")

    content_issues = {"unexpected_tool","wrong_or_missing_number","missing_answer_fact"}
    content_mismatch = sum(any(i in content_issues for i in c["issues"]) for c in cases)
    names = sorted({c["model"] for c in cases if isinstance(c.get("model"),str)
                    and re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,90}", c["model"])})
    return {
        "model": ", ".join(names) or "No model ID recorded",
        "time": str(result["finished_utc"])[:19].replace("T", " ") + " UTC",
        "status": status, "required": required, "attempted": attempted, "passed": passed,
        "both": both, "plan_only": plan_only, "offline": offline,
        "explanation_only": explanation_only, "mismatch": content_mismatch,
        "controls": len(controls), "controls_ok": controls_ok,
    }


def evidence_pair(original_path, retest_path):
    original_bytes = original_path.read_bytes()
    original = json.loads(original_bytes.decode("utf-8-sig"))
    retest = json.loads(retest_path.read_text(encoding="utf-8-sig"))
    first, second = summarize_evidence(original), summarize_evidence(retest)
    lineage = retest.get("recheck", {})
    if lineage.get("source_sha256") != hashlib.sha256(original_bytes).hexdigest():
        raise ValueError("The targeted retest refers to a different original report.")
    failures = {c["id"] for c in original["cases"] if not c["passed"]}
    retest_ids = [c["id"] for c in retest["cases"]]
    if set(retest_ids) != failures or len(retest_ids) != len(failures):
        raise ValueError("The retest must cover exactly the original failed cases.")
    amendments = lineage.get("oracle_amendments", [])
    second["event_close_amended"] = any(
        a.get("id") == "creator_efficiency" and a.get("source_expected_numbers") == [337.14]
        and a.get("current_expected_numbers") == [348.57] for a in amendments
    )
    return first, second


def evidence_frame(original, retest):
    frame = Image.new("RGB", (1440, 1100), "#102D37")
    draw = ImageDraw.Draw(frame)
    def line(x, y, value, size, color="white", bold=False, width=1270):
        while size > 16 and draw.textlength(value, font=font(size, bold)) > width:
            size -= 1
        draw.text((x, y), value, font=font(size, bold), fill=color)

    teal, pale = "#B1EEDD", "#D7E7EB"
    draw.rectangle((0, 0, 1440, 12), fill="#72CFBA")
    line(80, 64, "CAMPUSFEST GROWTHOS", 24, teal, True)
    line(80, 123, "Gemini live verification", 51, bold=True)
    line(80, 207, "Two account-backed evaluations. The browser footage used the offline analyst.", 28, pale)
    for x, title, report in [(80, "Original evaluation", original), (744, "Retest of original failures", retest)]:
        draw.rounded_rectangle((x, 293, x+616, 758), radius=16, fill="#244854")
        line(x+28, 324, title, 32, teal, True, 560)
        line(x+28, 386, f"{report['passed']}/{report['required']} strict turn checks passed", 34, bold=True, width=560)
        line(x+28, 465, f"{report['both']} fully live (plan + explanation)", 26, width=560)
        line(x+28, 511, f"{report['plan_only']} planner only   /   {report['offline']} local fallback", 26, width=560)
        line(x+28, 557, f"{report['mismatch']} turns with tool, number or fact mismatches", 24, width=560)
        line(x+28, 603, f"{report['controls_ok']}/{report['controls']} local execution checks passed", 26, teal, True, 560)
        line(x+28, 667, report["model"], 21, pale, width=560)
        line(x+28, 704, f"{report['time']}   /   Run {report['status']}", 21, pale, width=560)
    line(80, 803, "The targeted retest covers only the original failed turns.", 28, bold=True)
    if retest["event_close_amended"]:
        line(80, 853, "One expected answer changed to the event-close cost: INR 61,000 / 175 = INR 348.57.", 25, pale)
    line(80, 946, "Run the full evaluation in PowerShell", 25, pale)
    draw.text((80, 994), r".\gemini.ps1 -Verify", font=font(36, mono=True), fill=teal)
    return frame


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg",default=shutil.which("ffmpeg"))
    parser.add_argument("--screens",type=Path,default=ROOT/"submission"/"screenshots"/"workspace")
    parser.add_argument("--evidence",type=Path,default=ROOT/"docs"/"gemini_verification.json")
    parser.add_argument("--retest",type=Path,default=ROOT/"docs"/"gemini_recheck.json")
    parser.add_argument("--output",type=Path,default=ROOT/"submission"/"CampusFest_GrowthOS_Demo.mp4")
    a=parser.parse_args()
    if not a.ffmpeg:
        parser.error("Provide --ffmpeg with a local FFmpeg binary supporting libx264")
    original, retest = evidence_pair(a.evidence, a.retest)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="growthos-film-") as d:
        frames=Path(d)
        listing=[]
        for i,(name,duration,title,detail) in enumerate(SCENES):
            with Image.open(a.screens/(name+".png")) as shot:
                shot=shot.convert("RGB")
                shot.thumbnail((1440,990),Image.Resampling.LANCZOS)
                frame=Image.new("RGB",(1440,1100),"#102D37")
                frame.paste(shot,((1440-shot.width)//2,0))
            draw=ImageDraw.Draw(frame)
            draw.text((26,992),"RECORDED WITH THE OFFLINE DATA-QUERY ANALYST",font=font(16,True),fill="#99D5CB")
            draw.text((26,1017),title,font=font(26,True),fill="#B1EEDD")
            draw.text((26,1055),detail,font=font(22),fill="white")
            filename=f"frame{i:02d}.png"
            frame.save(frames/filename)
            listing += ["file '"+filename+"'",f"duration {duration}"]
        evidence_frame(original, retest).save(frames/"gemini.png")
        listing += ["file 'gemini.png'", "duration 12", "file 'gemini.png'"]
        (frames/"sequence.txt").write_text("\n".join(listing)+"\n",encoding="utf-8")
        output=frames/"demo.mp4"
        subprocess.run([a.ffmpeg,"-hide_banner","-loglevel","error","-y","-f","concat","-safe","1","-i","sequence.txt",
                        "-r","12","-pix_fmt","yuv420p","-c:v","libx264","-preset","fast","-crf","17",
                        "-movflags","+faststart",str(output)],cwd=frames,check=True)
        subprocess.run([a.ffmpeg,"-hide_banner","-loglevel","error","-xerror","-i",str(output),"-f","null","-"],check=True)
        shutil.copyfile(output,a.output)
        print(f"Full H.264 decode passed. Original {original['passed']}/{original['required']}; "
              f"targeted retest {retest['passed']}/{retest['required']}.")


if __name__=="__main__":
    main()