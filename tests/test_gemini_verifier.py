"""Offline tests of verifier behavior. These tests never count as live Gemini evidence."""
import json
import pytest

from scripts import verify_gemini_live as verifier


def genuine(**changes):
    return {"mode":"Gemini planner + explanation (gemini-test-model)", "tool":"metric",
            "text":"There were 2,050 unique verified external attendees.\n\nGemini interpretation: The attendance target was missed.",
            "inference":{"model":"gemini-test-model","planned":True,"explained":True,"error":""}} | changes


def test_matcher_needs_correct_data_as_well_as_two_stages():
    case=verifier.CASES[0]
    assert verifier.evaluate(case,genuine())["passed"]
    assert not verifier.evaluate(case,genuine(text="There were 12,050 attendees."))["passed"]
    assert not verifier.evaluate(case,genuine(tool="rank"))["passed"]
    assert not verifier.evaluate(case,genuine(mode="Deterministic data-query mode"))["passed"]
    assert not verifier.evaluate(case,genuine(text="Unverified local reply 2,050."))["passed"]
    assert not verifier.evaluate(case,genuine(text="Wrong evidence 1,500.\n\nGemini interpretation: 2,050."))["passed"]


@pytest.mark.parametrize("inf",[
    {},{"model":"other","planned":True,"explained":True,"error":""},
    {"model":"gemini-test","planned":True,"explained":False,"error":""},
    {"model":"gemini-test","planned":False,"explained":True,"error":""},
    {"model":"gemini-test","planned":"true","explained":True,"error":""},
    {"model":"gemini-test","planned":True,"explained":True,"error":"rate_limited"},
])
def test_reject_partial_or_fallback_inference(inf):
    assert not verifier.evaluate(verifier.CASES[0],genuine(inference=inf))["passed"]


def test_matches_indian_format_signed_decimals_and_dates():
    assert verifier.has_number("INR 2,92,900.00",292900)
    assert verifier.has_number("INR −34,000.00",-34000)
    assert not verifier.has_number("As of 2025-04-13",13)
    assert not verifier.has_number("INR 34,000",-34000)
    assert verifier.has_number("Show-up is 68.75%",68.8)
    assert not verifier.has_number("INR 337.24",337.14)


def test_evidence_contains_only_predefined_facts():
    response=genuine(text="There were 2,050. Sample private error body: SECRET_SENTINEL; visitor name TEST_PRIVATE_NAME.")
    result=verifier.evaluate(verifier.CASES[0],response)
    assert result["matched"]["numbers"]==[2050]
    assert "SECRET_SENTINEL" not in json.dumps(result) and "TEST_PRIVATE_NAME" not in json.dumps(result)
    response["inference"]["error"]="HTTP 429; debug token=SECRET_SENTINEL"
    evidence=verifier.evaluate(verifier.CASES[0],response)
    assert evidence["error"]=="rate_limited" and "SECRET_SENTINEL" not in json.dumps(evidence)


def test_cases_have_unique_ids_and_preserve_true_dialogue():
    ids=[c.id for c in verifier.CASES]
    assert len(set(ids))==len(ids)>=25
    queries={c.id:c for c in verifier.CASES}
    assert queries["rank_before"].prompt==queries["rank_after"].prompt
    assert tuple(queries[k].thread for k in ("rank_before","diagnose","recommend","preview_cancel","preview_confirm"))==("action",)*5
    assert queries["rank_before"].day==queries["rank_after"].day=="2025-04-07"


def test_preflight_is_zero_call_and_incomplete(monkeypatch,tmp_path):
    for key in ("GEMINI_API_KEY","GOOGLE_API_KEY"): monkeypatch.delenv(key,raising=False)
    monkeypatch.setattr(verifier,"LocalService",lambda _:pytest.fail("offline preflight attempted to start a service"))
    path=tmp_path/"evidence.json"
    assert verifier.run(path,0)==2
    data=json.loads(path.read_text())
    assert data["status"]=="blocked" and data["stop_reason"]=="missing_credentials"
    assert data["cases"]==[] and data["attempted_live"]==data["passed_live"]==0
    assert data["finished_ist"].endswith("+05:30") and data["finished_utc"].endswith("+00:00")


def test_quota_failure_stops_without_consuming_following_turns(monkeypatch,tmp_path):
    calls=[]
    class SimulatedLimit:
        def __init__(self,path): pass
        def close(self): pass
        def call(self,action,data):
            calls.append(action)
            return genuine(mode="Deterministic data-query mode (provider unavailable)",
                           inference={"model":"gemini-test","planned":False,"explained":False,"error":"rate_limited"})
    monkeypatch.setattr(verifier,"LocalService",SimulatedLimit)
    monkeypatch.setenv("GEMINI_API_KEY","UNIT_TEST_SENTINEL")
    path=tmp_path/"evidence.json"
    assert verifier.run(path,0)==2
    assert calls==["chat"]
    data=json.loads(path.read_text())
    assert data["status"]=="blocked" and data["stop_reason"]=="rate_limited"
    assert data["attempted_live"]==1 and data["passed_live"]==0 and not data["cases"][0]["passed"]
    assert "UNIT_TEST_SENTINEL" not in path.read_text()


def test_bad_grounding_scores_failure_and_runs_independent_cases(monkeypatch,tmp_path):
    root_case=verifier.Case("rank_before","First fixture question",("metric",),(2050,))
    dependent=verifier.Case("diagnose","A dependent question",("diagnose",))
    independent=verifier.Case("final_visitors","An independent count",("metric",),(2050,))
    monkeypatch.setattr(verifier,"CASES",[root_case,dependent,independent])
    calls=[]
    class SimulatedReplies:
        def __init__(self,path): pass
        def close(self): pass
        def call(self,action,data=None):
            if action=="records": return {"tasks":[],"activity":[{"spend":40000}]}
            calls.append(data["question"])
            if len(calls)==1:
                return genuine(inference={"model":"gemini-test","planned":True,"explained":False,"error":"ungrounded_explanation"})
            return genuine()
    monkeypatch.setattr(verifier,"LocalService",SimulatedReplies)
    monkeypatch.setenv("GOOGLE_API_KEY","UNIT_TEST_SENTINEL")
    path=tmp_path/"evidence.json"
    assert verifier.run(path,0)==1
    data=json.loads(path.read_text())
    assert calls==[root_case.prompt,independent.prompt]
    assert data["attempted_live"]==2 and data["passed_live"]==1 and data["status"]=="failed"
    assert any(s["id"]=="diagnose" for s in data["skipped"])


def source_fixture(path,failed=(),unattempted=(),status="failed",failed_controls=()):
    """Synthetic full-report fixture. Never write to the default live evidence path."""
    report=verifier.report()
    for case in verifier.CASES:
        if case.id in unattempted: continue
        passed=case.id not in failed
        report["cases"].append({"id":case.id,"prompt":case.prompt,"as_of":case.day,"sandbox":case.sandbox,
            "campaign_filters":list(case.ids) if case.ids else None,"planned":True,"explained":passed,
            "error":"" if passed else "ungrounded_explanation","model":"gemini-test","passed":passed,
            "expected":{"numbers":list(case.numbers)},"issues":[] if passed else ["no_gemini_explanation"]})
    report.update(status=status,finished_utc=verifier.utc(),attempted_live=len(report["cases"]),
                  passed_live=sum(r["passed"] for r in report["cases"]))
    report["control_checks"]=[{"name":name,"passed":name not in failed_controls} for name in verifier.CONTROL_OWNER]
    if status!="blocked":
        report["skipped"]=[{"id":x,"reason":"prerequisite_failed"} for x in unattempted]
    path.write_text(json.dumps(report),encoding="utf-8")
    return report


def test_recheck_rejects_running_partial_mismatched_and_alias(tmp_path):
    source=tmp_path/"full.json"
    out=tmp_path/"recheck.json"
    row=source_fixture(source,["day_one"])
    for update in ({"status":"running"},{"finished_utc":None},{"attempted_live":0},{"required_live":2},{"cases":row["cases"][:-1]}):
        source.write_text(json.dumps(row|update))
        original=source.read_bytes()
        with pytest.raises(ValueError): verifier.run(out,0,failed_source=source)
        assert source.read_bytes()==original and not out.exists()
    source.write_text(json.dumps(row))
    with pytest.raises(ValueError,match="separate"):
        verifier.run(source,0,failed_source=source)
    assert not out.exists()


def test_empty_recheck_and_preflight_need_no_service(tmp_path,monkeypatch):
    source,out=tmp_path/"full.json",tmp_path/"recheck.json"
    monkeypatch.setattr(verifier,"LocalService",lambda *a:pytest.fail("Started a service"))
    source_fixture(source,status="passed")
    assert verifier.run(out,0,failed_source=source,check_source_only=True)==3
    assert not out.exists()
    assert verifier.run(out,0,failed_source=source)==0
    data=json.loads(out.read_bytes())
    assert data["status"]=="not_required" and data["attempted_live"]==0
    ids=[c.id for c in verifier.CASES]
    source_fixture(source,status="blocked",unattempted=ids)
    assert verifier.run(out,0,failed_source=source)==2
    data=json.loads(out.read_bytes())
    assert data["status"]=="blocked" and data["recheck"]["source_unattempted_ids"]==ids
    source_fixture(source,failed=["identified"],status="blocked",unattempted=ids[4:])
    assert verifier.run(out,0,failed_source=source,check_source_only=True)==0
    with pytest.raises(ValueError): verifier.recheck_plan(out)


def test_recheck_records_quota_and_preserves_source(tmp_path,monkeypatch):
    import hashlib
    source,out=tmp_path/"full.json",tmp_path/"recheck.json"
    source_fixture(source,failed=["day_one","day_two"],status="blocked",
                   unattempted=[c.id for c in verifier.CASES[4:]])
    original=source.read_bytes()
    calls=[]
    class FakeQuota:
        def __init__(self,db): pass
        def close(self): pass
        def call(self,action,data):
            calls.append((action,data["question"]))
            return genuine(mode="Deterministic data-query mode (provider unavailable)",
                           inference={"model":"gemini-test","planned":False,"explained":False,"error":"rate_limited"})
    monkeypatch.setattr(verifier,"LocalService",FakeQuota)
    monkeypatch.setenv("GEMINI_API_KEY","UNIT_TEST_SENTINEL")
    assert verifier.run(out,0,failed_source=source)==2
    evidence=json.loads(out.read_bytes())
    assert source.read_bytes()==original and evidence["recheck"]["source_sha256"]==hashlib.sha256(original).hexdigest()
    assert len(calls)==1 and evidence["stop_reason"]=="rate_limited"
    assert evidence["passed_live"]==0 and evidence["required_live"]==2
    assert evidence["recheck_results"]["target_failed"]==["day_one"]
    assert evidence["recheck_results"]["target_unattempted"]==["day_two"]
    assert evidence["recheck"]["source_unattempted_ids"]==[c.id for c in verifier.CASES[4:]]
    assert "UNIT_TEST_SENTINEL" not in out.read_text()


def test_recheck_rebuilds_ledger_conversation_confirm_cancel_and_experiment(tmp_path,monkeypatch):
    source,out=tmp_path/"full.json",tmp_path/"recheck.json"
    targets=["overlay_spend","task_listing","experiments"]
    source_fixture(source,failed=targets,failed_controls=["repeated confirmation is idempotent"])
    original=source.read_bytes()
    storage={"tasks":[],"activity":[],"experiments":[]}
    calls=[]
    questions={c.prompt:c for c in verifier.CASES}
    class FixtureService:
        def __init__(self,db): self.pending=False
        def close(self): pass
        def call(self,action,data=None):
            if action=="records": return storage
            if action=="save":
                storage[data["kind"]].append(data["record"])
                return {"id":"local"}
            if action=="snapshot":
                assert storage["activity"]==[{"campaign_id":"C02","date":verifier.PRE,"spend":40000,
                                              "description":"Synthetic evaluator-only Paid Social invoice"}]
                return {"overview":{"spend":292900}}
            prompt=data["question"]
            calls.append(prompt)
            if prompt=="Cancel":
                self.pending=False
                return {"tool":"cancel"}
            if prompt=="Confirm":
                if not self.pending: return {"tool":"confirm_task","text":"no pending proposal"}
                storage["tasks"].append({"id":"test-task","campaign_id":"C03","priority":"High","owner":"Nisha Rao",
                                         "deadline":"2025-04-10","insight":"Creator Partners"})
                self.pending=False
                return {"tool":"confirm_task","text":"saved"}
            case=questions[prompt]
            if case.id=="rank_after" and not storage["activity"]:
                case=next(c for c in verifier.CASES if c.id=="rank_before")
            if case.thread and case.id!="rank_before": assert data["conversation"]=="same-session"
            if case.id=="overlay_spend": assert len(storage["activity"])==1
            if case.id=="task_listing": assert len(storage["tasks"])==1
            if case.id=="experiments": assert len(storage["experiments"])==1
            if case.id in {"preview_cancel","preview_confirm"}: self.pending=True
            facts=" ".join(map(str,case.numbers))+" "+" ".join(t.split("|")[0] for t in case.terms)
            return genuine(tool=case.tools[0],text=facts+"\n\nGemini interpretation: fixture",
                           conversation="same-session")
    monkeypatch.setenv("GEMINI_API_KEY","UNIT_TEST_SENTINEL")
    monkeypatch.setattr(verifier,"LocalService",FixtureService)
    assert verifier.run(out,0,failed_source=source)==0
    data=json.loads(out.read_bytes())
    assert data["recheck_results"]["target_passed"]==targets
    assert data["recheck_results"]["target_controls_passed"]==["repeated confirmation is idempotent"]
    assert data["recheck"]["supporting_case_ids"]==["rank_before","diagnose","recommend","preview_cancel","preview_confirm"]
    assert data["required_live"]==8 and data["passed_live"]==8
    assert calls.count("Cancel")==1 and calls.count("Confirm")==3
    assert source.read_bytes()==original


def test_amended_event_close_oracle_rechecks_old_green_without_rewriting_source(tmp_path):
    source=tmp_path/"full.json"
    full=source_fixture(source,status="passed")
    entry=next(r for r in full["cases"] if r["id"]=="creator_efficiency")
    entry["expected"]["numbers"]=[337.14]
    source.write_text(json.dumps(full))
    raw=source.read_bytes()
    plan=verifier.recheck_plan(source)
    assert plan["target_case_ids"]==["creator_efficiency"] and not plan["source_failed_case_ids"]
    change=plan["oracle_amendments"][0]
    assert change["source_passed"] and change["current_expected_numbers"]==[348.57]
    assert source.read_bytes()==raw
    case=next(c for c in verifier.CASES if c.id=="creator_efficiency")
    assert case.numbers==(348.57,) and case.prompt==entry["prompt"]


def test_prefers_local_report_and_protects_packaged_source(tmp_path,monkeypatch):
    published,local=tmp_path/"published.json",tmp_path/"local.json"
    monkeypatch.setattr(verifier,"PUBLISHED",published)
    monkeypatch.setattr(verifier,"OUTPUT",local)
    source_fixture(published,status="passed")
    assert verifier.default_source()==published
    with pytest.raises(ValueError,match="read-only"):
        verifier.run(published,failed_source=published)
    local.write_text("{}")
    assert verifier.default_source()==local


def test_recheck_distinguishes_interrupted_dispatch_from_never_attempted(tmp_path,monkeypatch):
    source,out=tmp_path/"full.json",tmp_path/"recheck.json"
    source_fixture(source,failed=["day_one","day_two"])
    class LostReply:
        def __init__(self,path): pass
        def close(self): pass
        def call(self,action,data):
            raise verifier.LocalFailure("local_request_failed")
    monkeypatch.setenv("GEMINI_API_KEY","UNIT_TEST_SENTINEL")
    monkeypatch.setattr(verifier,"LocalService",LostReply)
    assert verifier.run(out,0,failed_source=source)==2
    result=json.loads(out.read_bytes())["recheck_results"]
    assert result["target_no_result"]==["day_one"] and result["target_unattempted"]==["day_two"]
