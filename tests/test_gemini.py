"""Synthetic transport tests. These do not constitute evidence of live model use."""
import json
from io import BytesIO
from urllib.error import HTTPError

import pytest

from app import Service
from src import gemini, copilot


@pytest.fixture
def setup(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY","private-test-sentinel")
    monkeypatch.delenv("GOOGLE_API_KEY",raising=False)
    monkeypatch.delenv("GROWTHOS_MODEL",raising=False)
    monkeypatch.setenv("GROWTHOS_PROVIDER","gemini")
    gemini._choose_model.cache_clear()
    return Service(tmp_path/"operations.sqlite")


def response(value):
    return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps(value)}]}}]}


def catalog():
    return {"models":[{"name":"models/gemini-2.5-flash-lite","supportedGenerationMethods":["generateContent"]}]}


def plan(tool="metric", key="spend", ids=None):
    return {"tool":tool,"metric":key,"campaign_ids":ids or [],"dates":[],"order":""}


def test_round_trip_uses_actual_service_result_and_existing_campaign(setup, monkeypatch):
    calls=[]
    def fake(path,body=None):
        if body is None:return catalog()
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        calls.append(fields)
        if "evidence" in fields:
            return response({"explanation":"This is the signed expenditure for Paid Social.",
                             "supporting_quote":"net spend: INR 93,000.00"})
        return response(plan(ids=["C02"]))
    monkeypatch.setattr(gemini,"request",fake)
    ask=lambda **args:setup.dispatch("chat",dict(as_of="2025-04-20",**args))
    r=ask(question="Give me the bill for the social buy")
    assert r["inference"]==dict(model="gemini-2.5-flash-lite",planned=True,explained=True,error="")
    assert "93,000.00" in r["text"] and "Gemini interpretation" in r["text"]
    assert "93,000.00" in calls[1]["evidence"]
    assert "previous_campaign" in calls[0] and "person_id" not in json.dumps(calls)
    assert "private-test-sentinel" not in json.dumps([r,calls])
    ask(question="And this campaign?",conversation=r["conversation"])
    assert calls[2]["previous_campaign"]=="C02"


@pytest.mark.parametrize("failure",["rate_limited","access_denied","network_unavailable"])
def test_planning_fails_to_local_answer(setup,monkeypatch,failure):
    def fail(*args):raise gemini.Failure(failure)
    monkeypatch.setattr(gemini,"request",fail)
    r=setup.dispatch("chat",dict(question="How much did we spend?",as_of="2025-04-20"))
    assert "274,000" in r["text"] and not r["inference"]["planned"]
    assert r["inference"]["error"]==failure and "Deterministic" in r["mode"]


@pytest.mark.parametrize("kind",["new_number","wrong_quote","quota"])
def test_evidence_retained_if_explanation_fails(setup,monkeypatch,kind):
    def fake(path,body=None):
        if body is None:return catalog()
        if "evidence" not in json.loads(body["contents"][0]["parts"][0]["text"]):
            return response(plan())
        if kind=="quota":raise gemini.Failure("rate_limited")
        return response({"explanation":"Spend is 17.5% of budget.","supporting_quote":
                         "INR 274,000.00" if kind=="new_number" else "made up"})
    monkeypatch.setattr(gemini,"request",fake)
    r=setup.dispatch("chat",dict(question="How much did we spend?",as_of="2025-04-20"))
    assert r["inference"]["planned"] and not r["inference"]["explained"]
    assert "274,000" in r["text"] and "17.5%" not in r["text"]


def test_account_catalog_and_override(setup,monkeypatch):
    seen=[]
    def page(path):
        seen.append(path)
        names=["gemini-3-flash-preview","gemini-3-flash-image","gemini-2.5-pro"] if len(seen)%2 else ["gemini-3.1-flash-lite"]
        values={"models":[{"name":"models/"+n,"supportedGenerationMethods":["generateContent"]} for n in names]}
        if len(seen)%2:values["nextPageToken"]="next"
        return values
    monkeypatch.setattr(gemini,"request",page)
    assert gemini.model()=="gemini-3.1-flash-lite" and "pageToken=next" in seen[-1]
    assert gemini.model()=="gemini-3.1-flash-lite" and len(seen)==2
    monkeypatch.setenv("GROWTHOS_MODEL","nonexistent")
    with pytest.raises(gemini.Failure,match="model_unavailable"):gemini.model()


def test_explicit_date_beats_incidental_day_one_reference(setup,monkeypatch):
    monkeypatch.setenv("GROWTHOS_PROVIDER","offline")
    r=setup.dispatch("chat",dict(question="How many verified external visitors were there on April 13 alone, including repeat visitors from day one?",as_of="2025-04-20"))
    assert "1,345" in r["text"] and "2025-04-13" in r["text"]


@pytest.mark.parametrize("cutoff,day,amount",[
    ("event close","2025-04-13","348.57"),
    ("the end of the reporting window","2025-04-20","337.14"),
])
def test_cost_ranking_distinguishes_event_and_ledger_close(setup,monkeypatch,cutoff,day,amount):
    def fake(path,body=None):
        if body is None: return catalog()
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        if "evidence" not in fields:
            return response({**plan("rank","cost_per_attendee"),"dates":["2025-04-20"],"order":"descending"})
        assert fields["evidence_date_IST"]==day
        return response({"explanation":"Creator Partners had the highest acquisition cost per verified visitor.",
                         "supporting_quote":body["generationConfig"]["responseJsonSchema"]["properties"]["supporting_quote"]["enum"][0]})
    monkeypatch.setattr(gemini,"request",fake)
    r=setup.dispatch("chat",dict(question=f"Which acquisition campaign was most expensive per verified attendee at {cutoff}?",as_of="2025-04-20"))
    assert r["inference"]["explained"] and "Creator Partners" in r["text"] and amount in r["text"]


@pytest.mark.parametrize("day,formatted,explanation",[
    ("12","1,430","On April 12, 2025, 1430 external people were admitted."),
    ("13","1,345","On 13 April 2025, 1,345, including returning visitors, were admitted."),
])
def test_explanation_gets_resolved_day_and_accepts_equivalent_count(setup,monkeypatch,day,formatted,explanation):
    def fake(path,body=None):
        if body is None: return catalog()
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        if "evidence" not in fields: return response(plan(key="attendees"))
        assert fields["evidence_date_IST"]=="2025-04-"+day
        quotes=body["generationConfig"]["responseJsonSchema"]["properties"]["supporting_quote"]["enum"]
        quote=next(q for q in quotes if formatted in q)
        assert quote in fields["evidence"]
        return response({"explanation":explanation,"supporting_quote":quote})
    monkeypatch.setattr(gemini,"request",fake)
    r=setup.dispatch("chat",dict(question=f"How many visitors on April {day}?",as_of="2025-04-20"))
    assert formatted in r["text"] and r["inference"]["explained"]


@pytest.mark.parametrize("claim",["There were 12 attendees.","The count increased by 1430 percent.",
                                   "There were 1,431 visitors.","There were 1430 visitors on April 13."])
def test_report_date_is_not_spare_numeric_evidence(monkeypatch,claim):
    evidence="Verified visitors: 1,430."
    monkeypatch.setattr(gemini,"generate",lambda *args:{"explanation":claim,"supporting_quote":evidence})
    with pytest.raises(gemini.Failure,match="ungrounded_explanation"):
        gemini.explain("test","Who attended?", "metric",evidence,"2025-04-12")


def test_showup_explanation_can_cite_exact_ratio_instead_of_rounded_card(setup,monkeypatch):
    def fake(path,body=None):
        if body is None: return catalog()
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        if "evidence" not in fields: return response(plan(key="attendance_rate"))
        assert "1,925 of 2,800" in fields["evidence"]
        quote=next(q for q in body["generationConfig"]["responseJsonSchema"]["properties"]["supporting_quote"]["enum"] if "68.75%" in q)
        return response({"explanation":"The registered show-up rate was 68.75 percent.","supporting_quote":quote})
    monkeypatch.setattr(gemini,"request",fake)
    r=setup.dispatch("chat",dict(question="What share of registrants actually attended?",as_of="2025-04-20"))
    assert r["inference"]["explained"] and "68.8%" in r["text"] and "68.75%" in r["text"]


def test_existing_sandbox_entry_uses_current_snapshot_not_what_if(setup,monkeypatch):
    setup.ops.add_activity({"campaign_id":"C02","date":"2025-04-07","spend":40000,"description":"Test invoice"})
    def fake(path,body=None):
        if body is None: return catalog()
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        if "evidence" not in fields:
            allowed=body["generationConfig"]["responseJsonSchema"]["properties"]["tool"]["enum"]
            assert "scenario" not in allowed and "metric" in allowed and "budget" in allowed
            return response(plan(key="spend"))
        assert "292,900.00" in fields["evidence"]
        return response({"explanation":"This is the signed spend in the selected sandbox ledger.",
                         "supporting_quote":body["generationConfig"]["responseJsonSchema"]["properties"]["supporting_quote"]["enum"][0]})
    monkeypatch.setattr(gemini,"request",fake)
    question="What is the net marketing spend with my simulated ledger entry included?"
    answer=setup.dispatch("chat",dict(question=question,as_of="2025-04-07",sandbox=True))
    assert answer["inference"]["explained"] and "292,900.00" in answer["text"]
    assert not copilot._reads_posted_activity("What if we added a new invoice to the existing ledger?")


def test_catalog_fallback_reports_model_that_actually_answered(setup,monkeypatch):
    def fake(path,body=None):
        if not body:
            entries=catalog()
            entries["models"].append({"name":"models/gemini-3.1-flash-lite","supportedGenerationMethods":["generateContent"]})
            return entries
        if path.startswith("/gemini-3.1"):raise gemini.Failure("model_unavailable")
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        if "evidence" in fields:return response({"explanation":"This is signed expenditure.","supporting_quote":"INR 274,000.00"})
        return response(plan())
    monkeypatch.setattr(gemini,"request",fake)
    r=setup.dispatch("chat",dict(question="How much did we spend?",as_of="2025-04-20"))
    assert r["inference"]==dict(model="gemini-2.5-flash-lite",planned=True,explained=True,error="")


def test_unsupported_evidence_cannot_be_replaced_by_claim(setup,monkeypatch):
    def fake(path,body=None):
        if not body:return catalog()
        fields=json.loads(body["contents"][0]["parts"][0]["text"])
        if "evidence" in fields:return response({"explanation":"The weather was sunny.","supporting_quote":"Insufficient evidence"})
        return response(plan())
    monkeypatch.setattr(gemini,"request",fake)
    r=setup.dispatch("chat",dict(question="What was the festival weather?",as_of="2025-04-20"))
    assert r["tool"]=="unknown" and r["inference"]["error"]=="ungrounded_explanation"
    assert "sunny" not in r["text"]


@pytest.mark.parametrize("question,missing",[
    ("What was the weather during the festival?","weather observations"),
    ("What is attendee lifetime value?","purchase history"),
    ("How many visits were caused by Paid Social?","comparison group"),
])
def test_unknown_identifies_the_missing_evidence(setup,monkeypatch,question,missing):
    monkeypatch.setenv("GROWTHOS_PROVIDER","offline")
    result=setup.dispatch("chat",dict(question=question,as_of="2025-04-20"))
    assert result["tool"]=="unknown" and missing in result["text"] and "2025-04-20" in result["text"]


def test_http_uses_header_and_redacts_body(setup,monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY","precedence-test-sentinel")
    monkeypatch.setenv("OPENAI_API_KEY","other-fake-key")
    monkeypatch.delenv("GROWTHOS_PROVIDER")
    assert copilot.provider_status().startswith("Gemini")
    class Opener:
        def open(self, req, timeout):
            assert req.get_header("X-goog-api-key")=="precedence-test-sentinel"
            assert "sentinel" not in req.full_url
            raise HTTPError(req.full_url,429,"sensitive error detail",{},BytesIO(b"private-error-body"))
    monkeypatch.setattr(gemini,"build_opener",lambda *args:Opener())
    with pytest.raises(gemini.Failure) as err:gemini.request("?pageSize=1000")
    assert str(err.value)=="rate_limited"

