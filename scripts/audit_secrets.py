"""Offline release scan. Emit counts and rule names, never matched text or secret values."""
import argparse
from collections import Counter
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from zipfile import ZipFile, is_zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"submission"/"CampusFest_GrowthOS_Arick_Das.zip"


PATTERNS = {
    "Google API key": rb"(?:AIza[0-9A-Za-z_-]{35}|AQ\.[0-9A-Za-z_-]{40,})",
    "OpenAI or Anthropic key": rb"\bsk-(?:(?:proj|svcacct|admin|ant)-)?[A-Za-z0-9_-]{20,}",
    "GitHub or GitLab token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[\w-]{18,})",
    "Cloud or service token": rb"\b(?:(?:AKIA|ASIA)[A-Z0-9]{16}|ya29\.[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{16,}|(?:sk|rk)_live_[A-Za-z0-9]{16,}|SG\.[\w-]{16,}\.[\w-]{28,}|hf_[A-Za-z0-9]{24,})",
    "Encoded web token": rb"\beyJ[\w-]{8,}\.eyJ[\w-]{8,}\.[\w-]{12,}",
    "Private key": rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY(?: BLOCK)?-----|PuTTY-User-Key-File-[0-9]",
    "URI containing password": rb"(?i)\b(?:https?|postgres(?:ql)?|redis|mongodb(?:\+srv)?|mysql|amqps?)://[a-z0-9_%.-]{1,80}:[^\s/@\"'<>]{3,}@",
    "Authorization literal": rb"(?i)\b(?:bearer|basic)[ \t]+[A-Za-z0-9+/_=.-]{22,}",
    "Credential assignment": rb"""(?im)(?<![\w-])(?:[\w-]*[_-])?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token|password|passwd|client[_-]?secret|secret[_-]?(?:key|access[_-]?key))["']?\s*[:=]\s*["']?([a-z0-9_+./=~-]{8,})(?=["'\s,;}#]|$)""",
}
RULES = {name: re.compile(pattern) for name,pattern in PATTERNS.items()}
CONFIG_KEYS = ("GEMINI_API_KEY","GOOGLE_API_KEY","OPENAI_API_KEY","ANTHROPIC_API_KEY",
               "AWS_SECRET_ACCESS_KEY","GITHUB_TOKEN","GH_TOKEN","GITLAB_TOKEN","DATABASE_PASSWORD")
SENSITIVE_FILENAMES = {".env",".netrc","_netrc",".npmrc",".pypirc","id_rsa","id_ed25519",
                       "credentials.json","service-account.json","client_secret.json"}


def pdf_tool():
    found=shutil.which("pdftotext")
    if found: return found
    git_tool=Path(os.environ.get("ProgramFiles", "C:/Program Files"))/"Git"/"ucrt64"/"bin"/"pdftotext.exe"
    return str(git_tool) if git_tool.is_file() else None


class Scan:
    def __init__(self):
        self.hits=Counter()
        self.seen=set()
        self.nested=0
        self.pdftotext=pdf_tool()
        self.exact=tuple(v.encode() for k in CONFIG_KEYS if (v:=os.getenv(k)) and len(v)>=8)

    def content(self, payload):
        for name,regex in RULES.items():
            if regex.search(payload): self.hits[name]+=1
        if any(v in payload for v in self.exact): self.hits["configured credential"]+=1

    def visit(self, name, payload, depth=0):
        if depth>8: raise ValueError("Container nesting exceeds scanner limit")
        # Names are inspected but are never displayed.
        base=Path(name).name.lower()
        self.content(name.encode("utf-8"))
        if (base in SENSITIVE_FILENAMES or (base.startswith(".env.") and base!=".env.example")
                or base.endswith((".p12",".pfx",".key"))):
            self.hits["credential file name"]+=1
        digest=hashlib.sha256(payload).digest()
        if digest in self.seen: return
        self.seen.add(digest)
        self.content(payload)
        if b"\x00" in payload:
            # ASCII credential characters in UTF-16 LE/BE data are interleaved with NUL.
            self.content(payload.replace(b"\x00",b""))
        if is_zipfile(io.BytesIO(payload)):
            with ZipFile(io.BytesIO(payload)) as archive:
                self.content(archive.comment)
                for entry in archive.infolist():
                    if not entry.is_dir():
                        self.nested+=1
                        self.content(entry.comment)
                        self.visit(entry.filename,archive.read(entry),depth+1)
        elif payload.startswith(b"%PDF"):
            if not self.pdftotext: raise ValueError("Install Poppler pdftotext to inspect PDF text")
            with tempfile.TemporaryDirectory(prefix="growthos-audit-") as scratch:
                source=Path(scratch)/"document.pdf"
                source.write_bytes(payload)
                proc=subprocess.run([self.pdftotext,"-enc","UTF-8",source.as_posix(),"-"],capture_output=True)
                if proc.returncode: raise ValueError("PDF text extraction failed")
                self.content(proc.stdout)
        elif payload.startswith(b"SQLite format 3\x00"):
            # Inspect complete logical records as well as the raw pages.
            with sqlite3.connect(":memory:") as db:
                db.deserialize(payload)
                db.execute("PRAGMA query_only=ON")
                for line in db.iterdump(): self.content(line.encode("utf-8"))


def git(*arguments):
    result=subprocess.run(["git",*arguments],cwd=ROOT,capture_output=True)
    if result.returncode: raise ValueError("Git index read failed")
    return result.stdout


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip",type=Path,default=OUT)
    parser.add_argument("--package-only",action="store_true")
    parser.add_argument("--ocr-text",action="store_true",help="Inspect piped OCR text; emit only a pass/fail count.")
    args=parser.parse_args()
    scan=Scan()
    if args.ocr_text:
        scan.content(sys.stdin.buffer.read())
        print(f"OCR credential rule detections: {sum(scan.hits.values())}.")
        return int(bool(scan.hits))
    try:
        with ZipFile(args.zip) as archive:
            members=sum(not entry.is_dir() for entry in archive.infolist())
        scan.visit("submission.zip",args.zip.read_bytes())
        tracked=0
        if not args.package_only:
            for record in git("ls-files","--stage","-z").split(b"\0"):
                if not record: continue
                index,name_bytes=record.split(b"\t",1)
                mode,oid,stage=index.split()
                if stage!=b"0" or mode not in (b"100644",b"100755"): raise ValueError("Unexpected Git index entry")
                name=name_bytes.decode("utf-8")
                scan.visit(name,(ROOT/name).read_bytes())
                scan.visit(name,git("cat-file","blob",oid.decode("ascii")))
                tracked+=1
        print(f"Scanned {members} ZIP members, {tracked} tracked working files and {tracked} index blobs; "
              f"{len(scan.seen)} distinct payloads inspected including nested Office archives.")
        if scan.hits:
            print("Potential matches by rule only:",dict(scan.hits))
            return 1
        print("0 detected credentials. No matched content or credential values printed.")
        return 0
    except (ValueError,OSError,sqlite3.Error,RuntimeError):
        print("Incomplete audit: an input, Git object or document could not be inspected.")
        return 2


if __name__=="__main__":
    raise SystemExit(main())
