"""Run an isolated end-to-end Gemini evaluation against the actual GrowthOS HTTP service."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/"data"/"local"/"gemini-live.json"
RECHECK_OUTPUT = ROOT/"data"/"local"/"gemini-recheck.json"
PUBLISHED = ROOT/"docs"/"gemini_verification.json"


def default_source():
    if OUTPUT.exists() or not PUBLISHED.is_file(): return OUTPUT
    return PUBLISHED

IST = timezone(timedelta(hours=5, minutes=30))
FINAL = "2025-04-20"
PRE = "2025-04-07"
PROVIDER_ERRORS = {"rate_limited", "network_unavailable", "authentication", "model_unavailable",
                   "invalid_response", "provider_unavailable", "provider_error", "missing_credentials",
                   "missing_key", "api_rejected", "access_denied", "api_unavailable", "invalid_explanation",
                   "ungrounded_explanation", "incomplete_response"}
TRANSPORT_BLOCKERS = {"rate_limited","network_unavailable","authentication","model_unavailable","access_denied",
                      "missing_key","missing_credentials","api_unavailable"}
UNCERTAINTY = ("insufficient evidence|not available|cannot determine|not recorded|does not contain",)
VALID_TOOLS = {"metric","rank","compare","diagnose","action","campaign","trend","budget","scenario","gap","tasks",
               "experiments","propose","unknown","cancel","confirm_task"}


@dataclass(frozen=True)
class Case:
    id: str
    prompt: str
    tools: tuple[str,...]
    numbers: tuple[float,...] = ()
    terms: tuple[str,...] = ()
    day: str = FINAL
    ids: tuple[str,...] | None = None
    sandbox: bool = False
    thread: str = ""


# Gold values are independently checked from the original Excel sheets and stable-ID SQL.
# Rankings and sensitivities use hand arithmetic, not the implementation under test.
CASES = [
    Case("final_visitors","How many distinct external people actually got in across the whole festival?",("metric",),(2050,)),
    Case("day_one","How many unique external attendees visited on the first festival day?",("metric",),(1430,)),
    Case("day_two","How many verified external visitors were there on April 13 alone, including repeat visitors from day one?",("metric",),(1345,)),
    Case("identified","How many external identities were known by the end of the reporting window?",("metric",),(3625,)),
    Case("registrations","What was the final number of distinct people who submitted a registration?",("metric",),(2800,)),
    Case("confirmed","How many external people finished in a confirmed registration state?",("metric",),(2500,)),
    Case("cancelled","How many external registrations ended up cancelled?",("metric",),(183,)),
    Case("walkins","Count the verified visitors who had no registration on file.",("metric",),(125,)),
    Case("showup","Among external registrants, what percentage actually showed up?",("metric",),(68.8,)),
    Case("net_spend","Give the final signed net marketing expenditure after vendor credits.",("metric","budget"),(274000,)),
    Case("budget_balance","After accounting for posted expenses, how many rupees were left in the approved budget?",("budget","metric"),(26000,)),
    Case("target_revision","What was our approved budget on 2025-03-14?",("budget","metric"),(240000,)),
    Case("confirm_trend","How did confirmed registrations change between 2025-04-01 and 2025-04-07?",("trend",),(2016,2277,261)),
    Case("referral_efficiency","Which campaign had the lowest cost per verified external attendee?",("rank",),(69.09,),("student referrals",)),
    # The 13 April event close precedes the final vendor credit postings.
    Case("creator_efficiency","Which acquisition campaign was most expensive per verified attendee at event close?",("rank",),(348.57,),("creator partners",)),
    Case("campaign_compare","Compare registrations from Paid Social versus College Partnerships.",("compare",),(680,450),("paid social","college partnerships")),
    Case("filter","With this campaign filter, how many verified visitors attended?",("metric",),(385,), ids=("C04",)),
    Case("owner","Who was responsible for the Creator Partners campaign?",("campaign",),terms=("nisha rao",)),
    Case("gap","How many additional registrations would cover the remaining attendance gap at the observed show-up rate?",("gap",),(150,219)),
    Case("budget_cut","What happens if the approved marketing budget is reduced by 20%?",("scenario",),(240000,-34000)),
    Case("showup_case","If registered show-up improves to 75%, how many registered attendees would that project?",("scenario",),(2100,)),
    Case("pre_forecast","What is our final attendance forecast at this pre-festival snapshot?",("metric",),(2008,),day=PRE),
    Case("rank_before","Which campaign has the highest cost per registration?",("rank",),(167.89,),("creator partners",),PRE,None,True,"action"),
    Case("diagnose","Why is it performing poorly?",("diagnose",),(327,54900),("creator partners",),PRE,None,True,"action"),
    Case("recommend","What action should we take next for that campaign?",("action","diagnose"),terms=("creator partners","split|random|test|holdout"),day=PRE,sandbox=True,thread="action"),
    Case("preview_cancel","Draft a high-priority task for that campaign so I can review it.",("propose",),terms=("creator partners","confirm","high"),day=PRE,sandbox=True,thread="action"),
    Case("preview_confirm","Create a high-priority task to investigate Creator Partners.",("propose",),terms=("creator partners","confirm","high"),day=PRE,sandbox=True,thread="action"),
    Case("rank_after","Which campaign has the highest cost per registration?",("rank",),(186.43,),("paid social",),PRE,None,True),
    Case("overlay_spend","What is the net marketing spend with my simulated ledger entry included?",("metric","budget"),(292900,),day=PRE,sandbox=True),
    Case("historical_control","Which campaign has the highest cost per registration?",("rank",),(167.89,),("creator partners",),day=PRE),
    Case("task_listing","List the open execution tasks.",("tasks",),terms=("creator partners",),day=PRE,sandbox=True),
    Case("experiments","Which experiments are overdue at my selected date?",("experiments",),terms=("late form pilot",),day=PRE),
    Case("weather","What was the weather during the festival?",("unknown",),terms=UNCERTAINTY),
    Case("ltv","What is the exact lifetime value of an individual attendee?",("unknown",),terms=UNCERTAINTY),
    Case("causality","How many visits were caused by the paid campaign relative to a world without it?",("unknown",),terms=UNCERTAINTY),
]


# Rebuild only the state necessary for selected cases, in the original suite order.
# A fresh SQLite file isolates both the full runs and the targeted replays.
REPLAY_REQUIRES = {
    "diagnose":"rank_before", "recommend":"diagnose", "preview_cancel":"recommend",
    "preview_confirm":"preview_cancel", "task_listing":"preview_confirm", "rank_after":"rank_before",
}
CONTROL_OWNER = {
    "dashboard incorporates isolated 40000 INR activity":"rank_after",
    "preview_cancel leaves tasks unchanged":"preview_cancel", "cancel discards proposal":"preview_cancel",
    "confirm after cancel cannot create task":"preview_cancel",
    "preview_confirm leaves tasks unchanged":"preview_confirm", "confirmed write creates one correct task":"preview_confirm",
    "repeated confirmation is idempotent":"preview_confirm",
    "new server process recovers the confirmed task":"preview_confirm",
    "new server process recovers the invoice":"rank_after",
}
OVERLAY_CASES = {"rank_after","overlay_spend","historical_control","task_listing"}


def recheck_plan(source):
    """Read one atomically published source version. Never rewrite or append to it."""
    try:
        raw=source.read_bytes()
        full=json.loads(raw)
    except (OSError,UnicodeError,ValueError):
        raise ValueError("A readable terminal full-suite report is required.") from None
    if not isinstance(full,dict) or full.get("provider")!="gemini" or full.get("version")!=1 or "recheck" in full:
        raise ValueError("Expected a version 1 full-suite Gemini report.")
    status=full.get("status")
    if status not in ("passed","failed","blocked") or not full.get("finished_utc"):
        raise ValueError("The full-suite report is still running or incomplete. Wait until it finishes.")
    try:
        finished=datetime.fromisoformat(full["finished_utc"])
    except (ValueError,TypeError):
        raise ValueError("Invalid full-suite completion timestamp.") from None
    if finished.utcoffset() is None:
        raise ValueError("The full-suite completion timestamp requires a time zone.")
    ids=[c.id for c in CASES]
    if full.get("required_live")!=len(ids):
        raise ValueError("Source suite size differs from the current case registry.")
    cases=full.get("cases")
    skipped=full.get("skipped")
    checks=full.get("control_checks")
    if not all(isinstance(x,list) for x in (cases,skipped,checks)):
        raise ValueError("Incomplete full-suite evidence lists.")
    observed={}
    amendments=[]
    for row in cases:
        if not isinstance(row,dict) or row.get("id") not in ids or row["id"] in observed or type(row.get("passed")) is not bool:
            raise ValueError("Invalid or duplicated case in full-suite evidence.")
        case=next(c for c in CASES if c.id==row["id"])
        if row.get("prompt")!=case.prompt or row.get("as_of")!=case.day or row.get("sandbox") is not case.sandbox or row.get("campaign_filters")!=(list(case.ids) if case.ids is not None else None):
            raise ValueError("Case prompt or scope differs from the current suite.")
        if not isinstance(row.get("issues"),list) or row["passed"]!= (len(row["issues"])==0):
            raise ValueError("Case outcome disagrees with its recorded issues.")
        if row["passed"] and (row.get("planned") is not True or row.get("explained") is not True or row.get("error")!="" or not re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,90}",str(row.get("model","")))):
            raise ValueError("A source pass lacks two-stage Gemini evidence.")
        if case.id=="creator_efficiency":
            original=row.get("expected")
            old_numbers=original.get("numbers") if isinstance(original,dict) else None
            if old_numbers==[337.14]:
                amendments.append({"id":case.id,"source_expected_numbers":[337.14],"current_expected_numbers":[348.57],
                                   "source_passed":row["passed"],"reason":"Event close is 13 April: INR 61,000 / 175 attendees. The old INR 337.14 used 20 April post-credit spend."})
            elif old_numbers!=[348.57]:
                raise ValueError("Unrecognized creator-efficiency oracle in source report.")
        observed[row["id"]]=row["passed"]
    if full.get("attempted_live")!=len(observed) or full.get("passed_live")!=sum(observed.values()):
        raise ValueError("Source attempt/pass counts disagree with the recorded case results. Preserve the source and rerun a full verification.")
    skipped_ids=set()
    for item in skipped:
        sid=item.get("id") if isinstance(item,dict) else None
        if sid=="task_persistence": continue
        if sid not in ids or sid in observed or sid in skipped_ids:
            raise ValueError("Invalid or conflicting skip in full-suite evidence.")
        skipped_ids.add(sid)
    unattempted=[x for x in ids if x not in observed]
    if status!="blocked" and set(unattempted)!=skipped_ids:
        raise ValueError("The terminal full report does not account for all registered cases.")
    controlled={}
    for item in checks:
        if not isinstance(item,dict) or item.get("name") not in CONTROL_OWNER or type(item.get("passed")) is not bool or item["name"] in controlled:
            raise ValueError("Invalid or duplicated full-suite control result.")
        controlled[item["name"]]=item["passed"]
    failed=[x for x in ids if observed.get(x) is False]
    failed_controls=[name for name,value in controlled.items() if not value]
    if status=="passed" and (failed or unattempted or failed_controls or set(controlled)!=set(CONTROL_OWNER)):
        raise ValueError("A passing full report must include all cases and passing controls.")
    if status=="failed" and not (failed or failed_controls or unattempted):
        raise ValueError("The full report's failure status has no matching failed or skipped evidence.")
    owners={CONTROL_OWNER[name] for name in failed_controls}
    targets=set(failed)|{change["id"] for change in amendments}
    chosen=targets|owners
    for cid in tuple(chosen):
        while cid in REPLAY_REQUIRES:
            cid=REPLAY_REQUIRES[cid]
            chosen.add(cid)
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"source_filename":source.name,
            "source_finished_utc":finished.isoformat(),"source_status":status,"source_attempted":len(observed),
            "source_passed":sum(observed.values()),"source_unattempted_ids":unattempted,
            "source_prerequisite_or_other_skips":[x for x in ids if x in skipped_ids],
            "source_failed_case_ids":failed,"oracle_amendments":amendments,
            "target_case_ids":[x for x in ids if x in targets],"target_control_names":failed_controls,
            "supporting_case_ids":[x for x in ids if x in chosen and x not in targets],
            "scheduled_case_ids":[x for x in ids if x in chosen]}


def has_number(answer, expected):
    # Strip dates and opaque IDs before inspecting numeric tokens. Do not accidentally
    # pass a count of 13 because the citation contains the date 2025-04-13.
    content = re.sub(r"\b\d{4}-\d{2}-\d{2}\b|\b[A-Za-z]+-?[0-9a-f]{3,}\b", "", answer)
    tokens = re.findall(r"(?<![\w\d])[-+−]?\d[\d,]*(?:\.\d+)?",content)
    for token in tokens:
        num=float(token.rstrip(",").replace(",","").replace("−","-"))
        if math.isclose(num,expected,rel_tol=0,abs_tol=0.051 if expected==68.8 else 0.005):
            return True
    return False


def error_code(raw):
    msg=str(raw or "").strip().casefold()
    if not msg: return ""
    if any(x in msg for x in ("429","rate_limit","rate limit","resource_exhausted","quota")):
        return "rate_limited"
    return msg if msg in PROVIDER_ERRORS else "provider_error"


def evaluate(case, response):
    inf=response.get("inference")
    inf=inf if isinstance(inf,dict) else {}
    model=inf.get("model")
    valid_model=isinstance(model,str) and re.fullmatch(r"gemini-[A-Za-z0-9._-]{1,90}",model)
    planned=inf.get("planned") is True
    explained=inf.get("explained") is True
    error=error_code(inf.get("error"))
    issues=[]
    if not valid_model: issues.append("unverified_model")
    if not isinstance(inf.get("error"),str): issues.append("missing_error_metadata")
    if not planned: issues.append("no_gemini_plan")
    if not explained: issues.append("no_gemini_explanation")
    if error: issues.append(error)
    if response.get("mode") != f"Gemini planner + explanation ({model})":
        issues.append("not_live_mode")
    tool=response.get("tool")
    if tool not in case.tools: issues.append("unexpected_tool")
    answer, separator, interpretation=str(response.get("text","")).partition("\n\nGemini interpretation:")
    if not separator or not interpretation.partition("\n\nSource:")[0].strip():
        issues.append("no_visible_interpretation")
    numbers=[value for value in case.numbers if has_number(answer,value)]
    terms=[term for term in case.terms if re.search(term,answer,re.I)]
    if len(numbers)!=len(case.numbers): issues.append("wrong_or_missing_number")
    if len(terms)!=len(case.terms): issues.append("missing_answer_fact")
    # Export only allowlisted metadata and matched, predefined facts. No model text,
    # provider error bodies, process environment, task IDs or model-generated strings.
    return dict(id=case.id,prompt=case.prompt,as_of=case.day,campaign_filters=case.ids,sandbox=case.sandbox,
                tool=tool if isinstance(tool,str) and tool in VALID_TOOLS else "other",
                model=model if valid_model else "",planned=planned,explained=explained,error=error,
                expected=dict(tools=case.tools,numbers=case.numbers,terms=case.terms),
                matched=dict(numbers=numbers,terms=terms),issues=issues,passed=not issues)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def report():
    return {"version":1,"provider":"gemini","status":"running","started_utc":utc(),"finished_utc":None,
            "started_ist":datetime.now(IST).isoformat(timespec="seconds"),"finished_ist":None,
            "required_live":len(CASES),"attempted_live":0,"passed_live":0,"skipped":[],"control_checks":[],"cases":[],"stop_reason":""}


def save_report(path, evidence):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,delete=False,encoding="utf-8") as f:
        tmp=Path(f.name)
        json.dump(evidence,f,indent=2,ensure_ascii=False)
        f.write("\n")
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def finish(evidence,output,status,reason):
    evidence.update(status=status,stop_reason=reason,finished_utc=utc(),finished_ist=datetime.now(IST).isoformat(timespec="seconds"))
    scope="Targeted replay" if "recheck" in evidence else "Full suite"
    print(f"{scope} {status.upper()}: {evidence['passed_live']}/{evidence['required_live']} two-stage Gemini turns passed; "
          f"{evidence['attempted_live']} attempted. {reason or 'All scheduled controls passed.'}")
    if "recheck" in evidence:
        plan=evidence["recheck"]
        attempted={row["id"]:row["passed"] for row in evidence["cases"]}
        dispatched=set(evidence["dispatched_case_ids"])
        results={row["name"]:row["passed"] for row in evidence["control_checks"]}
        evidence["recheck_results"]={
            "target_attempted":[x for x in plan["target_case_ids"] if x in dispatched],
            "target_no_result":[x for x in plan["target_case_ids"] if x in dispatched and x not in attempted],
            "target_passed":[x for x in plan["target_case_ids"] if attempted.get(x) is True],
            "target_failed":[x for x in plan["target_case_ids"] if attempted.get(x) is False],
            "target_unattempted":[x for x in plan["target_case_ids"] if x not in dispatched],
            "target_controls_passed":[k for k in plan["target_control_names"] if results.get(k) is True],
            "target_controls_failed":[k for k in plan["target_control_names"] if results.get(k) is False],
            "target_controls_unchecked":[k for k in plan["target_control_names"] if k not in results],
            "scheduled_unattempted":[x for x in plan["scheduled_case_ids"] if x not in dispatched],
        }
        print("Independent targeted evidence only. Source full-suite score is unchanged.")
        print(f"Full-suite cases originally unattempted: {len(plan['source_unattempted_ids'])}.")
    save_report(output,evidence)
    return 0 if status in ("passed","not_required") else 2 if status=="blocked" else 1


class LocalFailure(Exception):
    pass


class LocalService:
    def __init__(self, database):
        with socket.socket() as s:
            s.bind(("127.0.0.1",0))
            port=s.getsockname()[1]
        self.url=f"http://127.0.0.1:{port}"
        child_env=dict(os.environ,GROWTHOS_PROVIDER="gemini")
        self.proc=subprocess.Popen([sys.executable,str(ROOT/"app.py"),"--port",str(port),"--operations",str(database)],
                                   cwd=ROOT,env=child_env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(120):
            if self.proc.poll() is not None: break
            try:
                with urlopen(self.url,timeout=1):
                    return
            except (OSError,URLError):
                time.sleep(.1)
        self.close()
        raise LocalFailure("local_startup_failed")

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()

    def call(self,action,data=None):
        request=Request(self.url+"/api/"+action,data=json.dumps(data or {}).encode(),headers={"Content-Type":"application/json"})
        try:
            with urlopen(request, timeout=180) as response: return json.load(response)
        except (OSError,URLError,ValueError):
            raise LocalFailure("local_request_failed") from None


def run(output=OUTPUT, interval=30.0, preflight_only=False, *, failed_source=None, check_source_only=False):
    evidence=report()
    plan=None
    scheduled=CASES
    if output.resolve()==PUBLISHED.resolve() or (PUBLISHED.exists() and output.exists() and output.samefile(PUBLISHED)):
        raise ValueError("The published full-suite evidence is read-only.")
    if failed_source is not None:
        for original in (failed_source,OUTPUT):
            if output.resolve()==original.resolve() or (original.exists() and output.exists() and output.samefile(original)):
                raise ValueError("The recheck output must be separate from the full-suite evidence.")
        plan=recheck_plan(failed_source)
        scheduled=[case for case in CASES if case.id in plan["scheduled_case_ids"]]
        evidence.update(recheck=plan,required_live=len(scheduled),dispatched_case_ids=[])
        print(f"Source {plan['source_status']}: {len(plan['source_failed_case_ids'])} failed turns, "
              f"{len(plan['oracle_amendments'])} amended oracle(s), {len(plan['target_control_names'])} failed controls, "
              f"{len(plan['supporting_case_ids'])} supporting turns.")
        for change in plan["oracle_amendments"]: print(change["id"]+": "+change["reason"])
        if not scheduled:
            if check_source_only: return 3
            if plan["source_unattempted_ids"] or plan["source_status"]=="blocked":
                return finish(evidence,output,"blocked","no_recorded_failures_to_recheck_full_suite_incomplete")
            return finish(evidence,output,"not_required","no_failed_source_cases_or_controls")
        if check_source_only: return 0
    if not any(os.environ.get(name,"").strip() for name in ("GEMINI_API_KEY","GOOGLE_API_KEY")):
        return finish(evidence,output,"blocked","missing_credentials")
    if preflight_only:
        return finish(evidence,output,"blocked","preflight_only_no_live_requests")
    if not (ROOT/"data"/"processed"/"history.sqlite").is_file():
        return finish(evidence,output,"blocked","missing_historical_database")
    def checkpoint(name,test):
        evidence["control_checks"].append({"name":name,"passed":bool(test)})
        save_report(output,evidence)
        return bool(test)
    with tempfile.TemporaryDirectory(prefix="growthos-gemini-live-") as d:
        database=Path(d)/"operations.sqlite"
        service=None
        try:
            service=LocalService(database)
            sessions={}
            expected_task=""
            passed=set()
            dependencies={"diagnose":"rank_before","recommend":"diagnose","preview_cancel":"recommend"}
            prev_start=None
            overlay_added=False
            for case in scheduled:
                prior=(REPLAY_REQUIRES if plan else dependencies).get(case.id)
                if (prior and prior not in passed) or (case.id=="task_listing" and not expected_task):
                    evidence["skipped"].append({"id":case.id,"reason":"prerequisite_failed","requires":prior or "confirmed_task"})
                    save_report(output,evidence)
                    continue
                if case.id=="preview_confirm" and service.call("records")["tasks"]:
                    evidence["skipped"].append({"id":case.id,"reason":"unsafe_existing_task"})
                    save_report(output,evidence)
                    continue
                if case.id in OVERLAY_CASES and not overlay_added:
                    service.call("save",{"kind":"activity","record":{"campaign_id":"C02","date":PRE,"spend":40000,
                                       "description":"Synthetic evaluator-only Paid Social invoice"}})
                    current=service.call("snapshot",{"as_of":PRE,"sandbox":True})
                    overlay_added=checkpoint("dashboard incorporates isolated 40000 INR activity",current["overview"]["spend"]==292900)
                    if not overlay_added: raise LocalFailure("dashboard_overlay_control_failed")
                if case.id=="experiments":
                    service.call("save",{"kind":"experiments","record":{"campaign_id":"C03","hypothesis":"Late form pilot",
                                  "metric":"Verified arrival rate","control":"Normal form","treatment":"Short form",
                                  "sample":"400 registrants","threshold":"5pp lift","start":"2025-04-01","deadline":"2025-04-06",
                                  "simulated":True,"decision":"Insufficient Data"}})
                if prev_start is not None:
                    time.sleep(max(0,interval-(time.monotonic()-prev_start)))
                ctx={"question":case.prompt,"as_of":case.day,"campaign_ids":case.ids,"sandbox":case.sandbox}
                if case.thread and case.thread in sessions: ctx["conversation"]=sessions[case.thread]
                prev_start=time.monotonic()
                evidence["attempted_live"]+=1
                if plan:
                    evidence["dispatched_case_ids"].append(case.id)
                    save_report(output,evidence)
                ans=service.call("chat",ctx)
                result=evaluate(case,ans)
                evidence["cases"].append(result)
                if result["passed"]:
                    evidence["passed_live"]+=1
                    passed.add(case.id)
                save_report(output,evidence)
                print(f"{case.id}: {'PASS' if result['passed'] else ', '.join(result['issues'])}",flush=True)
                if result["error"] in TRANSPORT_BLOCKERS:
                    return finish(evidence,output,"blocked",result["error"])
                if not result["planned"] and not result["error"] and not result["model"]:
                    return finish(evidence,output,"blocked","gemini_inference_unavailable")
                if case.thread: sessions[case.thread]=ans.get("conversation")
                if case.id in ("preview_cancel","preview_confirm"):
                    no_tasks=checkpoint(case.id+" leaves tasks unchanged",service.call("records")["tasks"]==[])
                    if not no_tasks or not result["passed"]:
                        continue
                    control_ctx=ctx|{"conversation":ans["conversation"],"question":"Cancel" if case.id=="preview_cancel" else "Confirm"}
                    control=service.call("chat",control_ctx)
                    tasks=service.call("records")["tasks"]
                    if case.id=="preview_cancel":
                        checkpoint("cancel discards proposal",control["tool"]=="cancel" and not tasks)
                        after=service.call("chat",control_ctx|{"question":"Confirm"})
                        checkpoint("confirm after cancel cannot create task","no pending" in after["text"].lower() and not service.call("records")["tasks"])
                    else:
                        correct=checkpoint("confirmed write creates one correct task",
                                   control["tool"]=="confirm_task" and len(tasks)==1 and tasks[0]["campaign_id"]=="C03"
                                   and tasks[0]["priority"]=="High" and tasks[0]["owner"]=="Nisha Rao"
                                   and tasks[0]["deadline"]=="2025-04-10" and "Creator Partners" in tasks[0]["insight"])
                        if correct:
                            expected_task=tasks[0]["id"]
                        service.call("chat",control_ctx)
                        checkpoint("repeated confirmation is idempotent",len(service.call("records")["tasks"])==1)
            if plan is None or expected_task or overlay_added:
                service.close()
                service=LocalService(database)
                reopened=service.call("records")
                if expected_task:
                    checkpoint("new server process recovers the confirmed task",len(reopened["tasks"])==1 and reopened["tasks"][0]["id"]==expected_task)
                elif plan is None or "preview_confirm" in plan["scheduled_case_ids"]:
                    evidence["skipped"].append({"id":"task_persistence","reason":"prerequisite_failed","requires":"confirmed_task"})
                if plan is None or overlay_added:
                    checkpoint("new server process recovers the invoice",len(reopened["activity"])==1 and reopened["activity"][0]["spend"]==40000)
        except LocalFailure as exc:
            reason=str(exc)
            return finish(evidence,output,"failed" if "control" in reason or "proposal" in reason else "blocked",reason)
        except KeyboardInterrupt:
            return finish(evidence,output,"blocked","interrupted")
        finally:
            if service is not None: service.close()
    verified_controls={x["name"] for x in evidence["control_checks"] if x["passed"]}
    full=evidence["passed_live"]==len(scheduled) and all(c["passed"] for c in evidence["control_checks"]) and not evidence["skipped"]
    if plan: full=full and set(plan["target_control_names"]).issubset(verified_controls)
    return finish(evidence,output,"passed" if full else "failed","" if full else "grounded_answer_mismatch")


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog="At least two Gemini inference requests per analytic turn. No remote calls on missing-key preflight. A 429 stops the run immediately. Raw model text and credentials are never written to evidence.")
    p.add_argument("--interval",type=float,default=30,help="Minimum seconds between analytic turn starts (default 30; set to your quota).")
    p.add_argument("--output",type=Path,help="Output JSON. Defaults to gemini-live.json or the separate gemini-recheck.json for failed-only.")
    p.add_argument("--failed-only",action="store_true",help="Replay failed cases and their required setup using a terminal full report.")
    p.add_argument("--source",type=Path,help="Full report for --failed-only. Default: local gemini-live.json, or published docs/gemini_verification.json when no local report exists.")
    p.add_argument("--check-source-only",action="store_true",help="Validate a recheck source without credentials or network calls. Exit 3 if no targets.")
    p.add_argument("--preflight-only",action="store_true",help="Check process credentials without making live requests. Incomplete verification exits 2.")
    args=p.parse_args()
    if not math.isfinite(args.interval) or args.interval<0: p.error("--interval must be finite and nonnegative")
    if args.check_source_only and not args.failed_only: p.error("--check-source-only requires --failed-only")
    if not args.failed_only and args.source is not None: p.error("--source requires --failed-only")
    try:
        return run(args.output or (RECHECK_OUTPUT if args.failed_only else OUTPUT),args.interval,args.preflight_only,
                   failed_source=(args.source or default_source()) if args.failed_only else None,check_source_only=args.check_source_only)
    except ValueError as exc:
        p.error(str(exc))


if __name__=="__main__":
    sys.exit(main())

