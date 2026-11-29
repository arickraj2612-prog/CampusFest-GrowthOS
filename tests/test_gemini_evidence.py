"""Offline validation of the two retained, aggregate-only Gemini reports."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from scripts.summarize_gemini import parse_evidence, parse_recheck

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"
FULL=(DOCS/"gemini_verification.json").read_bytes()
TARGETED=(DOCS/"gemini_recheck.json").read_bytes()


def test_linked_published_reports():
    full=parse_evidence(FULL)
    run=parse_recheck(TARGETED,FULL)
    assert (full["attempted_live"],full["passed_live"])==(35,28)
    assert (run["attempted_live"],run["passed_live"])==(7,7)
    assert run["recheck"]["source_sha256"]==hashlib.sha256(FULL).hexdigest()
    assert len(full["control_checks"])==9 and len(run["control_checks"])==2
    assert {row["id"] for row in full["cases"] if not row["passed"]}==set(run["recheck_results"]["target_passed"])
    assert next(r for r in run["cases"] if r["id"]=="creator_efficiency")["expected"]["numbers"]==[348.57]


@pytest.mark.parametrize("mutate",[
    lambda d:d.update(unexpected="UNAPPROVED_TEXT"),
    lambda d:d["recheck"].update(unexpected="UNAPPROVED_TEXT"),
    lambda d:d["recheck"].update(source_sha256="f"*64),
    lambda d:d["recheck"].update(source_bytes=10),
    lambda d:d["recheck"].update(source_filename="UNAPPROVED_TEXT"),
    lambda d:d["recheck"]["oracle_amendments"][0].update(reason="UNAPPROVED_TEXT"),
    lambda d:d["recheck"]["target_case_ids"].append("rank_before"),
    lambda d:d["recheck_results"]["target_passed"].pop(),
    lambda d:d["recheck_results"].update(unexpected="UNAPPROVED_TEXT"),
    lambda d:d["dispatched_case_ids"].reverse(),
    lambda d:d["cases"][0].update(model="UNAPPROVED_TEXT"),
    lambda d:d["cases"][0].update(model=""),
    lambda d:d["cases"][0]["matched"]["terms"].append("UNAPPROVED_TEXT"),
    lambda d:d["cases"][0].update(planned=False),
    lambda d:d["control_checks"].pop(),
    lambda d:d["control_checks"].append(dict(d["control_checks"][0])),
    lambda d:d["control_checks"][0].update(name="repeated confirmation is idempotent"),
    lambda d:d["control_checks"][0].update(passed=False),
    lambda d:d.update(status="running"),
])
def test_tampered_targeted_evidence_is_rejected(mutate):
    data=json.loads(TARGETED)
    mutate(data)
    with pytest.raises(ValueError): parse_recheck(json.dumps(data).encode(),FULL)


def test_exact_source_bytes_and_unique_json_keys_are_required():
    with pytest.raises(ValueError): parse_recheck(TARGETED,FULL+b"\n")
    with pytest.raises(ValueError): parse_recheck(TARGETED.replace(b'"version": 1',b'"version": 1, "version": 1',1),FULL)


def test_rebuild_from_extracted_reviewer_files(tmp_path):
    docs=tmp_path/"docs"
    docs.mkdir()
    (docs/"gemini_verification.json").write_bytes(FULL)
    (docs/"gemini_recheck.json").write_bytes(TARGETED)
    dest=tmp_path/"regenerated"
    subprocess.run([sys.executable,"-B",str(ROOT/"scripts/summarize_gemini.py"),
                    "--input",str(docs/"gemini_verification.json"),"--docs",str(dest)],check=True,
                   capture_output=True)
    assert (dest/"gemini_verification.json").read_bytes()==FULL
    assert (dest/"gemini_recheck.json").read_bytes()==TARGETED
    assert (dest/"gemini_verification.md").read_bytes()==(DOCS/"gemini_verification.md").read_bytes()
