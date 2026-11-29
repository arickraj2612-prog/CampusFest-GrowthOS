"""Build the shareable, credential-free Gemini audit from an existing verifier run."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

try:
    from .verify_gemini_live import CASES, Case, PROVIDER_ERRORS, VALID_TOOLS, REPLAY_REQUIRES, CONTROL_OWNER, OVERLAY_CASES
except ImportError:
    from verify_gemini_live import CASES, Case, PROVIDER_ERRORS, VALID_TOOLS, REPLAY_REQUIRES, CONTROL_OWNER, OVERLAY_CASES

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = {case.id:case for case in CASES}
ORIGINAL_START = "2026-11-29T20:07:21+00:00"
ORIGINAL_CREATOR_CHECK = Case("creator_efficiency","Which acquisition campaign was most expensive per verified attendee at event close?",
                              ("rank",),(337.14,),("creator partners",),day="2025-04-20")
CONTROL_NAMES = {
    "dashboard incorporates isolated 40000 INR activity", "preview_cancel leaves tasks unchanged",
    "preview_confirm leaves tasks unchanged", "cancel discards proposal", "confirm after cancel cannot create task",
    "confirmed write creates one correct task","repeated confirmation is idempotent",
    "new server process recovers the confirmed task","new server process recovers the invoice",
}
ISSUES = PROVIDER_ERRORS | {"unverified_model","missing_error_metadata","no_gemini_plan","no_gemini_explanation",
    "not_live_mode","unexpected_tool","wrong_or_missing_number","missing_answer_fact","no_visible_interpretation"}
STOP_REASONS = PROVIDER_ERRORS | {"","interrupted","missing_historical_database","preflight_only_no_live_requests",
    "local_startup_failed","local_request_failed","local_control_failed","unsafe_to_confirm_failed_proposal",
    "gemini_inference_unavailable","inference_incomplete","grounded_answer_mismatch"}
TOP_KEYS = set("version provider status started_utc finished_utc started_ist finished_ist required_live attempted_live passed_live skipped control_checks cases stop_reason".split())
CASE_KEYS = set("id prompt as_of campaign_filters sandbox tool model planned explained error expected matched issues passed".split())


def require(ok):
    if not ok:
        raise ValueError("Evidence failed schema or accounting validation. No evidence was published.")


def checked(data, *, scope=None, recheck=False):
    """Reject unrecognized keys and uncontrolled strings before copying any evidence bytes."""
    require(isinstance(data,dict) and set(data)==TOP_KEYS and type(data["version"]) is int and data["version"]==1 and data["provider"]=="gemini")
    scope=set(MANIFEST) if scope is None else set(scope)
    statuses={"running","passed","failed","blocked"} | ({"not_required"} if recheck else set())
    reasons=STOP_REASONS | ({"dashboard_overlay_control_failed","no_failed_source_cases_or_controls","no_recorded_failures_to_recheck_full_suite_incomplete"} if recheck else set())
    require(data["status"] in statuses and data["stop_reason"] in reasons)
    for key in ("started_utc","finished_utc","started_ist","finished_ist"):
        stamp=data[key]
        if key.startswith("finished") and data["status"]=="running":
            require(stamp is None)
        else:
            require(isinstance(stamp,str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\+00:00|\+05:30)",stamp))
            require(stamp.endswith("+00:00" if key.endswith("_utc") else "+05:30"))
            require(datetime.fromisoformat(stamp).tzinfo is not None)
    cases=data["cases"]
    require(isinstance(cases,list))
    seen=set()
    for row in cases:
        require(isinstance(row,dict) and set(row)==CASE_KEYS and row["id"] in scope and row["id"] not in seen)
        case=MANIFEST[row["id"]]
        if not recheck and case.id=="creator_efficiency" and data["started_utc"]==ORIGINAL_START:
            case=ORIGINAL_CREATOR_CHECK
        seen.add(case.id)
        require(row["prompt"]==case.prompt and row["as_of"]==case.day and row["sandbox"] is case.sandbox)
        require(row["campaign_filters"]==(list(case.ids) if case.ids is not None else None))
        require(row["expected"]=={"tools":list(case.tools),"numbers":list(case.numbers),"terms":list(case.terms)})
        matched=row["matched"]
        require(isinstance(matched,dict) and set(matched)=={"numbers","terms"})
        require(isinstance(matched["numbers"],list) and all(type(v) in (float,int) and v in case.numbers for v in matched["numbers"]))
        require(isinstance(matched["terms"],list) and all(t in case.terms for t in matched["terms"]))
        require(row["tool"] in VALID_TOOLS|{"other"} and row["error"] in PROVIDER_ERRORS|{""})
        require(isinstance(row["model"],str) and (not row["model"] or re.fullmatch(r"gemini-\d+(?:\.\d+)?-(?:flash|pro)(?:-lite)?(?:-(?:preview|exp))?(?:-\d{2,4}){0,3}",row["model"])))
        require(all(type(row[k]) is bool for k in ("planned","explained","passed")))
        require(isinstance(row["issues"],list) and all(i in ISSUES for i in row["issues"]))
        require(row["passed"]==(not row["issues"]) and (not row["explained"] or row["planned"]))
        issues=set(row["issues"])
        require(len(issues)==len(row["issues"]))
        require(bool(row["model"]) or not row["planned"])
        require(("unverified_model" in issues)==(not row["model"]))
        require(("no_gemini_plan" in issues)==(not row["planned"]) and ("no_gemini_explanation" in issues)==(not row["explained"]))
        require(not row["error"] or row["error"] in issues)
        require(("unexpected_tool" in issues)==(row["tool"] not in case.tools))
        require(("wrong_or_missing_number" in issues)==(matched["numbers"]!=list(case.numbers)))
        require(("missing_answer_fact" in issues)==(matched["terms"]!=list(case.terms)))
        if row["passed"]:
            require(row["planned"] and row["explained"] and not row["error"] and row["tool"] in case.tools)
            require(matched=={"numbers":list(case.numbers),"terms":list(case.terms)})
    require(all(type(data[k]) is int and data[k]>=0 for k in ("required_live","attempted_live","passed_live")))
    require(data["required_live"]==len(scope) and data["passed_live"]==sum(r["passed"] for r in cases))
    # The verifier increments attempted before issuing a request. An interrupted transport
    # can leave exactly one counted request without a completed per-case record.
    require(len(cases)<=data["attempted_live"]<=len(cases)+1)
    controls=data["control_checks"]
    require(isinstance(controls,list) and all(isinstance(c,dict) and set(c)=={"name","passed"} and c["name"] in CONTROL_NAMES and type(c["passed"]) is bool for c in controls))
    require(len({c["name"] for c in controls})==len(controls))
    skips=data["skipped"]
    require(isinstance(skips,list))
    skipped_ids=set()
    for entry in skips:
        require(isinstance(entry,dict) and entry.get("id") in scope|{"task_persistence"} and entry["id"] not in seen|skipped_ids)
        if entry.get("reason")=="prerequisite_failed":
            require(set(entry)=={"id","reason","requires"} and entry["requires"] in set(MANIFEST)|{"confirmed_task"})
        else:
            require(set(entry)=={"id","reason"} and entry["reason"]=="unsafe_existing_task")
        skipped_ids.add(entry["id"])
    require(data["attempted_live"]+len(skipped_ids & set(MANIFEST))<=data["required_live"])
    if data["status"]=="passed":
        require(not skips and seen==scope and data["passed_live"]==len(scope) and all(c["passed"] for c in controls))
        if not recheck: require({c["name"] for c in controls}==CONTROL_NAMES)
    return data


def counts(d):
    rows=d["cases"]
    both=sum(r["planned"] and r["explained"] for r in rows)
    return {"passed":d["passed_live"],"both_failed":both-d["passed_live"],
            "plan_only":sum(r["planned"] and not r["explained"] for r in rows),
            "local":sum(not r["planned"] and not r["explained"] for r in rows),
            "no_result":d["attempted_live"]-len(rows),"skipped":sum(s["id"] in MANIFEST for s in d["skipped"]),
            "control_passes":sum(c["passed"] for c in d["control_checks"])}


def parse_evidence(raw, *, require_terminal=True):
    """Validate these exact bytes. Terminal evidence is required for packaging."""
    def unique_keys(items):
        require(len(items)==len(dict(items)))
        return dict(items)
    data=checked(json.loads(raw,object_pairs_hook=unique_keys))
    if require_terminal:
        require(data["status"]!="running")
    return data


def parse_recheck(raw, original_raw):
    """Validate terminal, credential-free targeted evidence against the exact full-report bytes."""
    try:
        return _parse_recheck(raw, original_raw)
    except (KeyError, TypeError, ValueError, UnicodeError, OverflowError):
        raise ValueError("Targeted evidence failed schema, source or accounting validation.") from None


def _parse_recheck(raw, original_raw):
    def unique(items):
        require(len(items)==len(dict(items)))
        return dict(items)
    def identical(left,right):
        # JSON distinguishes booleans from integers. Python container equality does not.
        return json.dumps(left,sort_keys=True,allow_nan=False)==json.dumps(right,sort_keys=True,allow_nan=False)
    original=parse_evidence(original_raw)
    data=json.loads(raw,object_pairs_hook=unique)
    require(isinstance(data,dict) and set(data)==TOP_KEYS|{"recheck","recheck_results","dispatched_case_ids"})
    plan=data["recheck"]
    require(isinstance(plan,dict) and plan.get("source_filename") in {"gemini-live.json","gemini_verification.json"})
    registry=list(MANIFEST)
    rows={r["id"]:r for r in original["cases"]}
    failed=[k for k in registry if k in rows and not rows[k]["passed"]]
    amended=[]
    old=rows.get("creator_efficiency")
    if old and old["expected"]["numbers"]==[337.14]:
        amended.append({"id":"creator_efficiency","source_expected_numbers":[337.14],"current_expected_numbers":[348.57],
                        "source_passed":old["passed"],"reason":"Event close is 13 April: INR 61,000 / 175 attendees. The old INR 337.14 used 20 April post-credit spend."})
    control_targets=[x["name"] for x in original["control_checks"] if not x["passed"]]
    target_set=set(failed)|{a["id"] for a in amended}
    targets=[k for k in registry if k in target_set]
    chosen=target_set|{CONTROL_OWNER[k] for k in control_targets}
    for cid in tuple(chosen):
        while cid in REPLAY_REQUIRES:
            cid=REPLAY_REQUIRES[cid]
            chosen.add(cid)
    scheduled=[k for k in registry if k in chosen]
    original_skips={x["id"] for x in original["skipped"]}
    expected_plan={"source_sha256":hashlib.sha256(original_raw).hexdigest(),"source_bytes":len(original_raw),
                   "source_filename":plan["source_filename"],"source_finished_utc":original["finished_utc"],
                   "source_status":original["status"],"source_attempted":original["attempted_live"],"source_passed":original["passed_live"],
                   "source_unattempted_ids":[k for k in registry if k not in rows],
                   "source_prerequisite_or_other_skips":[k for k in registry if k in original_skips],
                   "source_failed_case_ids":failed,"oracle_amendments":amended,"target_case_ids":targets,
                   "target_control_names":control_targets,"supporting_case_ids":[k for k in scheduled if k not in target_set],
                   "scheduled_case_ids":scheduled}
    require(identical(plan,expected_plan))
    checked({k:data[k] for k in TOP_KEYS},scope=scheduled,recheck=True)
    require(data["status"]!="running")
    start=datetime.fromisoformat(data["started_utc"])
    end=datetime.fromisoformat(data["finished_utc"])
    require(datetime.fromisoformat(original["finished_utc"])<=start<=end)
    require(start==datetime.fromisoformat(data["started_ist"]) and end==datetime.fromisoformat(data["finished_ist"]))
    dispatched=data["dispatched_case_ids"]
    require(isinstance(dispatched,list) and dispatched==[k for k in scheduled if k in dispatched] and len(dispatched)==data["attempted_live"])
    returned={r["id"]:r["passed"] for r in data["cases"]}
    require(list(returned)==dispatched[:len(returned)])
    skipped={s["id"] for s in data["skipped"]}
    require(not skipped.intersection(dispatched))
    for item in data["skipped"]:
        ident=item["id"]
        if item["reason"]=="unsafe_existing_task":
            require(ident=="preview_confirm")
        else:
            require(item["requires"] in {REPLAY_REQUIRES.get(ident), "confirmed_task" if ident in {"task_listing","task_persistence"} else None})
    for cid in dispatched:
        prior=REPLAY_REQUIRES.get(cid)
        if prior: require(returned.get(prior) is True)
    checks={c["name"]:c["passed"] for c in data["control_checks"]}
    require(len(checks)==len(data["control_checks"]))
    required_controls={k for k,v in CONTROL_OWNER.items() if v in chosen and v!="rank_after"}
    if chosen&OVERLAY_CASES:
        required_controls.update(k for k,v in CONTROL_OWNER.items() if v=="rank_after")
    require(set(checks)<=required_controls)
    results={"target_attempted":[k for k in targets if k in dispatched],
             "target_no_result":[k for k in targets if k in dispatched and k not in returned],
             "target_passed":[k for k in targets if returned.get(k) is True],
             "target_failed":[k for k in targets if returned.get(k) is False],
             "target_unattempted":[k for k in targets if k not in dispatched],
             "target_controls_passed":[k for k in control_targets if checks.get(k) is True],
             "target_controls_failed":[k for k in control_targets if checks.get(k) is False],
             "target_controls_unchecked":[k for k in control_targets if k not in checks],
             "scheduled_unattempted":[k for k in scheduled if k not in dispatched]}
    require(identical(data["recheck_results"],results))
    if data["status"]=="passed":
        require(bool(scheduled) and set(checks)==required_controls and data["stop_reason"]=="")
    elif data["status"]=="not_required":
        require(not scheduled and not checks and data["stop_reason"]=="no_failed_source_cases_or_controls")
    elif data["status"]=="failed":
        require(data["stop_reason"] and (len(returned)<len(scheduled) or not all(returned.values()) or not all(checks.values()) or bool(skipped)))
    else:
        require(data["stop_reason"] and data["stop_reason"]!="grounded_answer_mismatch")
    return data


def facts(items):
    nums=[format(n,",") for n in items["numbers"]]
    terms=[t.replace("|"," / ") for t in items["terms"]]
    return ", ".join(nums+terms) or "—"


def render(d,sha,recheck=None,recheck_sha=None):
    ct=counts(d)
    remaining=d["required_live"]-d["attempted_live"]-ct["skipped"]
    models=", ".join(sorted({r["model"] for r in d["cases"] if r["model"]})) or "No model recorded"
    n_controls=len(d["control_checks"])
    lines=["# Gemini live verification", "",
        f"**{d['passed_live']} of {d['required_live']} planned analytical turns passed** both Gemini stages and the independent expected-answer checks. The verifier's terminal status was **{d['status']}**. {d['attempted_live']} turns were attempted, with {ct['skipped']} explicitly skipped and {remaining} unreached.",
        "",f"**Run window (IST)** {d['started_ist']} to {d['finished_ist']}. **Model** `{models}`. **Terminal reason** `{d['stop_reason'] or 'all_checks_passed'}`.",
        "","| Analytical result | Turns |","|---|---:|",
        f"| Both model stages and expected tool and facts passed | {ct['passed']} |",
        f"| Both stages completed, expected tool or answer checks failed | {ct['both_failed']} |",
        f"| Gemini produced a plan; no accepted Gemini explanation | {ct['plan_only']} |",
        f"| Neither Gemini stage completed; local response | {ct['local']} |",
        f"| Attempt counted without a returned case result | {ct['no_result']} |",
        "",f"The five rows sum to {d['attempted_live']} attempts. The local controls below are counted separately. A correct number in a local response earns no live-Gemini pass.",
        "", "## Per-turn evidence", "",
        "‘Expected’ and ‘Matched’ show predeclared facts in the verified tool output, before the generated interpretation. Alternatives within one text check are separated by a slash. A missing match identifies a failed check. The verifier stores no raw answer, so a wrong replacement value cannot be reconstructed from this file.",
        "", "| Case | Expected tool → returned | Expected facts | Matched facts | Gemini plan / explanation | Result |","|---|---|---|---|---|---|"]
    for r in d["cases"]:
        stages=("yes" if r["planned"] else "no")+" / "+("yes" if r["explained"] else "no")
        issues=", ".join(r["issues"])
        lines.append(f"| `{r['id']}` | {' / '.join(r['expected']['tools'])} → {r['tool']} | {facts(r['expected'])} | {facts(r['matched'])} | {stages} | {'Pass' if r['passed'] else issues} |")
    if not d["cases"]: lines.append("| — | — | — | — | — | No returned cases |")
    err=Counter(r["error"] for r in d["cases"] if r["error"])
    if err:
        lines+=["","Provider or validation error categories recorded across turns: "+", ".join(f"`{k}` ({v})" for k,v in sorted(err.items()))+"."]
    if err.get("ungrounded_explanation"):
        lines+=["","An `ungrounded_explanation` entry means the application rejected the model-generated explanation under its grounding checks. The matched-facts column records whether the local calculation still supplied the expected value. The evidence file omits the rejected text and does not identify its precise validation failure."]
    rows={r["id"]:r for r in d["cases"]}
    def passed(key):
        return rows.get(key,{}).get("passed",False)
    if passed("rank_before") and passed("rank_after") and passed("historical_control"):
        lines+=["","The changed-data test passed on both sides of the simulated invoice. Creator Partners ranked highest at INR 167.89 per registration in the 7 April historical snapshot. After a simulated INR 40,000 Paid Social posting, Paid Social ranked highest at INR 186.43. Repeating the original historical query returned Creator Partners."]
    if "overlay_spend" in rows and not passed("overlay_spend"):
        r=rows["overlay_spend"]
        if r["tool"]=="scenario" and not r["matched"]["numbers"]:
            lines+=["","A separate question asked for the updated portfolio spend. The planner chose the scenario tool and the evidence did not contain INR 292,900. Although the invoice changed the dashboard and campaign ranking, this direct spending question failed."]
    unknown=["weather","ltv","causality"]
    if all(k in rows for k in unknown):
        lines+=["",f"Of three unsupported questions covering weather, attendee lifetime value and causal impact, {sum(passed(k) for k in unknown)} passed the two-stage uncertainty check."]
    legacy=next((r for r in d["cases"] if r["id"]=="creator_efficiency" and d["started_utc"]==ORIGINAL_START),None)
    if legacy:
        lines+=["","## Event close versus ledger close","",
            f"The original scorer marked `creator_efficiency` **{'passed' if legacy['passed'] else 'failed'}** using INR 337.14 as its expected Creator Partners cost per attendee. The question asked for event close. At the 13 April cutoff, INR 61,000 divided by 175 verified attendees gives **INR 348.57**. By 20 April, credits reduced spend to INR 59,000, giving **INR 337.14** for the same 175 people.",
            "",
            "The table and headline preserve the original scoring outcome. This case provides no independent verification of the event-close answer because the original check only recorded whether INR 337.14 appeared in the returned tool output. The redacted record cannot establish whether any other amount appeared. Future verification uses the corrected event-close expectation."]
    lines+=["","## Local controls and skipped work","",
            f"{ct['control_passes']} of {n_controls} recorded local controls passed."]
    if n_controls:
        lines+=["","| Control | Result |","|---|---|"]
        lines+=[f"| {c['name']} | {'Pass' if c['passed'] else 'Fail'} |" for c in d["control_checks"]]
    if d["skipped"]:
        lines+=["","| Explicitly skipped item | Reason |","|---|---|"]
        lines+=[f"| `{s['id']}` | {s['reason'].replace('_',' ')}"+(f" (`{s['requires']}`)" if s.get("requires") else "")+" |" for s in d["skipped"]]
    represented={r["id"] for r in d["cases"]}|{s["id"] for s in d["skipped"]}
    absent=[k for k in MANIFEST if k not in represented]
    if absent:
        lines+=["","Planned analytical cases with no returned or skipped record: "+", ".join(f"`{k}`" for k in absent)+"."]
    lines+=["","## Reproduce the audit without credentials","",
            "The distributed [JSON evidence](gemini_verification.json) is a byte-for-byte copy of the completed verifier evidence after strict schema, model-ID and content allowlist checks. It contains only fixed test prompts, aggregate expectations, matched expected facts, controlled status values and local control outcomes.",
            "",f"**SHA-256 of both the original and distributed JSON** `{sha}`.",
            "","From the project root, run `python scripts/summarize_gemini.py --input docs/gemini_verification.json`. The script reads local files and regenerates this report. Running the live verifier again is a separate operation.",""]
    if recheck is not None:
        current_passes={r["id"] for r in d["cases"] if r["passed"] and r["expected"]["numbers"]==list(MANIFEST[r["id"]].numbers)}
        current_passes.update(r["id"] for r in recheck["cases"] if r["passed"])
        plan=recheck["recheck"]
        revised=recheck["recheck_results"]
        successes=len(revised["target_passed"])
        headline=[
            f"**Original full run: {d['passed_live']}/{d['required_live']}. Targeted recheck: {successes}/{len(plan['target_case_ids'])}.** "
            f"Across the two runs, {len(current_passes)} of {len(MANIFEST)} distinct case IDs have a passing live result against the current expected facts. "
            "The recheck ran only its scheduled cases. A fresh complete suite on the revised application remains unverified.",
            "",
            f"The original process passed {ct['control_passes']}/{n_controls} local controls. The recheck passed "
            f"{sum(c['passed'] for c in recheck['control_checks'])}/{len(recheck['control_checks'])} recorded local controls. "
            "These figures are per run and exclude Gemini question counts.",
            "", "## Original full run","",
        ]
        lines[2:2]=headline
        for i,line in enumerate(lines):
            if "Future verification uses the corrected" in line:
                lines[i]=line.replace("Future verification uses the corrected event-close expectation.","The targeted recheck below uses the corrected event-close expectation.")
        insert=lines.index("## Reproduce the audit without credentials")
        section=["## Targeted live recheck","",
                 f"The recheck ran from {recheck['started_ist']} to {recheck['finished_ist']} IST. "
                 f"Terminal status **{recheck['status']}**. The verifier dispatched {recheck['attempted_live']} of {recheck['required_live']} scheduled analytical turns. "
                 f"The source hash and {plan['source_bytes']:,}-byte length tie this replay to the original JSON.",
                 "","| Rechecked case | Model | Expected tool → returned | Grounded facts matched | Plan / explanation | Result |",
                 "|---|---|---|---|---|---|"]
        for row in recheck["cases"]:
            section.append(f"| \x60{row['id']}\x60 | {row['model'] or '—'} | {' / '.join(row['expected']['tools'])} → {row['tool']} | {facts(row['matched'])} | "
                           f"{'yes' if row['planned'] else 'no'} / {'yes' if row['explained'] else 'no'} | {'Pass' if row['passed'] else ', '.join(row['issues'])} |")
        if "overlay_spend" in revised["target_passed"]:
            section+=["","The revised spend response returned INR 292,900 after the isolated INR 40,000 Paid Social posting. The original full run had already passed the separate campaign-ranking change."]
        if "creator_efficiency" in revised["target_passed"] and plan["oracle_amendments"]:
            section+=["","For the corrected 13 April event-close check, Creator Partners returned INR 348.57 per verified attendee. This result validates the revised expectation while preserving the original scorer's 20 April comparison."]
        for c in recheck["control_checks"]:
            section+=["",f"- {c['name']}: {'passed' if c['passed'] else 'failed'}."]
        if revised["target_unattempted"]: section+=["","Unattempted target IDs: "+", ".join(revised["target_unattempted"])+"."]
        if plan["source_unattempted_ids"]: section+=["","Originally unattempted case IDs: "+", ".join(plan["source_unattempted_ids"])+"."]
        lines[insert:insert]=section+[""]
        lines[-2:]=["**SHA-256 of the [targeted JSON](gemini_recheck.json)** \x60"+recheck_sha+"\x60. Both published JSON files preserve their original bytes.",
                    "","Reproduce this Markdown without credentials from an extracted project. Run \x60python scripts/summarize_gemini.py --input docs/gemini_verification.json --recheck docs/gemini_recheck.json\x60. The command validates both files, their linkage, per-turn checks, and the controls before rendering.",""]
    return "\n".join(lines)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=ROOT/"data"/"local"/"gemini-live.json")
    p.add_argument("--docs",type=Path,default=ROOT/"docs")
    p.add_argument("--recheck",type=Path,help="Targeted evidence. Defaults to the corresponding sibling recheck when present.")
    p.add_argument("--preview",action="store_true",help="Print counts for the current evidence without publishing files.")
    a=p.parse_args()
    try:
        raw=a.input.read_bytes()
        data=parse_evidence(raw,require_terminal=False)
        totals=counts(data)
        print(json.dumps({"status":data["status"],"attempted":data["attempted_live"],**totals},sort_keys=True))
        recheck_path=a.recheck
        if recheck_path is None:
            candidate=a.input.with_name("gemini_recheck.json" if a.input.name=="gemini_verification.json" else "gemini-recheck.json")
            if candidate.is_file(): recheck_path=candidate
        recheck=None
        targeted_raw=None
        targeted_sha=None
        if recheck_path is not None and data["status"]!="running":
            targeted_raw=recheck_path.read_bytes()
            recheck=parse_recheck(targeted_raw,raw)
            targeted_sha=hashlib.sha256(targeted_raw).hexdigest()
            print(json.dumps({"targeted_status":recheck["status"],"targeted_attempted":recheck["attempted_live"],"targeted_passed":recheck["passed_live"]}))
        if a.preview: return 0
        if data["status"]=="running":
            print("Evidence is still running. No final audit was written.")
            return 2
        digest=hashlib.sha256(raw).hexdigest()
        markdown=render(data,digest,recheck,targeted_sha)
        a.docs.mkdir(parents=True,exist_ok=True)
        json_out=a.docs/"gemini_verification.json"
        if json_out.resolve()!=a.input.resolve(): json_out.write_bytes(raw)
        if targeted_raw is not None:
            out=a.docs/"gemini_recheck.json"
            if out.resolve()!=recheck_path.resolve(): out.write_bytes(targeted_raw)
        (a.docs/"gemini_verification.md").write_text(markdown,encoding="utf-8",newline="\n")
        print("Published validated evidence and audit. SHA-256 "+digest)
        return 0
    except (OSError, ValueError, KeyError, TypeError):
        print("Could not validate the evidence file. No untrusted input was printed.")
        return 1


if __name__=="__main__":
    raise SystemExit(main())
