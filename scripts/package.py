"""Assemble the reviewer ZIP from a narrow file inventory; private interview notes stay local."""
import hashlib
import os
import re
import zipfile
from pathlib import Path
try:
    from .summarize_gemini import parse_evidence, parse_recheck
except ImportError:
    from summarize_gemini import parse_evidence, parse_recheck

ROOT = Path(__file__).resolve().parents[1]
NAME = "CampusFest_GrowthOS_Arick_Das"
OUT = ROOT / "submission" / (NAME+".zip")
GOOGLE_CREDENTIAL=re.compile(rb"(?:AIza[0-9A-Za-z_-]{35}|AQ\.[0-9A-Za-z_-]{40,})")
PATTERNS = [
    "README.md","app.py","run.cmd","run.ps1","gemini.ps1","setup.ps1",".env.example","requirements*.txt",
    "ui/index.html","ui/style.css","ui/app.js","src/*.py","tests/test*.py","scripts/*.py","scripts/*.ps1","scripts/*.java",
    "research/*.md","docs/*.md","docs/gemini_verification.json","docs/gemini_recheck.json","data/audit.py","data/raw/Attendee Dataset.xlsx",
    "data/raw/IIT BHU - RISA Labs Growth APM Assignment.pdf","data/processed/history.sqlite",
    "presentation/build_deck.py","presentation/test_strategy.py","presentation/editable_source/*.pptx",
    "presentation/rendered/slide-*.jpg","submission/*.pdf","submission/*.md","submission/*.mp4",
    "submission/screenshots/workspace/*.png","submission/screenshots/reviewer/*.png"
]


def build():
    original=(ROOT/"docs/gemini_verification.json").read_bytes()
    retest=(ROOT/"docs/gemini_recheck.json").read_bytes()
    parse_evidence(original)
    parse_recheck(retest, original)
    evidence={"docs/gemini_verification.json":original,"docs/gemini_recheck.json":retest}
    files=sorted({p for glob in PATTERNS for p in ROOT.glob(glob) if p.is_file() and p.name!="INTERVIEW_PREP.md"})
    entries=[]
    secrets=[v.encode() for name in ("GEMINI_API_KEY","GOOGLE_API_KEY","OPENAI_API_KEY")
             if (v:=os.getenv(name))]
    temp=OUT.with_suffix(".building")
    try:
        with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as archive:
            for file in files:
                relative=file.relative_to(ROOT).as_posix()
                payload=evidence[relative] if relative in evidence else file.read_bytes()
                if any(secret in payload for secret in secrets) or GOOGLE_CREDENTIAL.search(payload):
                    raise ValueError("A possible credential was found in a payload. Packaging stopped.")
                archive.writestr(NAME+"/"+relative,payload)
                entries.append(hashlib.sha256(payload).hexdigest()+"  "+relative)
            archive.writestr(NAME+"/SHA256SUMS.txt","\n".join(entries)+"\n")
        with zipfile.ZipFile(temp) as archive:
            if archive.testzip() is not None:raise ValueError("ZIP integrity check failed")
        temp.replace(OUT)
    finally:
        temp.unlink(missing_ok=True)
    print(f"{OUT}\n{len(files)} files plus SHA256SUMS.txt\n{OUT.stat().st_size:,} bytes")


if __name__=="__main__":
    build()

