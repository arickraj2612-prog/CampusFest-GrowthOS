"""Offline evaluation against the supplied immutable historical database and isolated writes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from src import copilot
from src.ops import Ops
from src.workspace import Workspace

FINAL = {"as_of":"2025-04-20","campaign_ids":None,"sandbox":False}


@pytest.fixture()
def lab(tmp_path,monkeypatch):
    monkeypatch.setenv("GROWTHOS_PROVIDER","offline")
    ops=Ops(tmp_path/"ops.sqlite",[f"C{i:02}" for i in range(1,8)]+["unattributed"])
    ws=Workspace(ops)
    def ask(q,previous=None,**change):
        ctx=FINAL|change
        return copilot.answer(q,(previous or {}).get("state",{}),ctx,ops,
                              lambda day,ids:ws.snapshot(day,ids,ctx["sandbox"]))
    return ops,ws,ask


@pytest.mark.parametrize("question,tool,expected",[
    ("How many unique external attendees visited on the first festival day?","metric","1,430"),
    ("How many visitors on 13 April?","metric","1,345"),
    ("Cumulative attendees through 2025-04-13?","metric","2,050"),
    ("How did confirmed registrations change between 2025-04-01 and 2025-04-07?","trend","261"),
    ("Which campaign generated the lowest cost per attendee?","rank","Student Referrals"),
    ("Who has the highest cost per attendee?","rank","337.14"),
    ("Which campaign has the largest registration-to-attendance bottleneck?","rank","Lowest"),
    ("Why is Paid Social performing poorly?","diagnose","Paid Social"),
    ("What happens if the approved budget is reduced by 20%?","scenario","2,601"),
    ("Which campaigns should receive additional investment?","rank","Student Referrals"),
    ("How many additional registrations are needed to achieve the attendance target?","gap","219"),
    ("What is projected attendance if show-up improves to 75%?","scenario","2,100"),
    ("What is the project budget remaining?","budget","26,000"),
    ("Did we secure 3,000 registrations?","metric","2,800"),
    ("How many registration forms?","metric","2,800"),
    ("How many confirmations?","metric","2,500"),
    ("How much did we spend on Paid Social?","metric","93,000"),
    ("What did the festival get in walk-ins?","metric","125"),
    ("What was the weather during the festival?","unknown","Insufficient evidence"),
    ("What is the exact lifetime value of an attendee?","unknown","Insufficient evidence"),
    ("What causal impact did Paid Social produce?","unknown","Insufficient evidence"),
    ("Compare Paid Social versus Creator Partners on cost per attendee","compare","337.14"),
    ("How many external people were identified?","metric","3,625"),
    ("How many impressions?","metric","1,029,015"),
    ("What did the events team record in landing page visits?","metric","24,645"),
    ("Which experiments are overdue?","experiments","0 matching"),
    ("List pending tasks","tasks","0 matching"),
    ("What is the Bengaluru stretch scenario?","scenario","3,200"),
    ("What is the historical budget utilization?","metric","91.3%"),
    ("Which campaign spends the fewest rupees per admission, ranked lowest?","rank","69.09"),
    ("How many cancellations?","metric","183"),
    ("Which city had the best weather for clicks?","unknown","Insufficient evidence"),
    ("How many people clicked?","metric","32,070"),
    ("What is the attendance forecast?","metric","2,050"),
])
def test_natural_language_evaluation(lab,question,tool,expected):
    reply=lab[2](question)
    assert reply["tool"]==tool
    assert expected in reply["text"]
    assert reply["mode"]=="Deterministic data-query mode"


def test_insight_to_action_and_restart(lab):
    ops,ws,ask=lab
    ctx={"as_of":"2025-04-07","sandbox":True}
    original=ask("Which campaign has the highest cost per registration?",**ctx)
    assert "Creator Partners" in original["text"] and "167.89" in original["text"]
    followup=ask("Why is it performing poorly?",original,**ctx)
    assert "Creator Partners" in followup["text"] and "Since 2025-03-31" in followup["text"]
    proposal=ask("Create a high-priority task to investigate this.",followup,**ctx)
    assert proposal["state"]["pending"]["task"]["priority"]=="High"
    assert ops.rows("tasks")==[]
    result=ask("Confirm",proposal,**ctx)
    reopened=Ops(ops.path)
    assert len(reopened.rows("tasks"))==1
    task=reopened.rows("tasks")[0]
    assert task["id"] in result["text"] and task["campaign_id"]=="C03" and task["insight"]
    assert "Creator Partners" in task["title"] and task["deadline"]=="2025-04-10"
    assert "no pending" in ask("Confirm",result,**ctx)["text"]
    assert ask("Confirm",proposal,**ctx)["text"]==result["text"]
    ops.add_activity({"campaign_id":"C02","date":"2025-04-07","spend":100000,"description":"Synthetic cost stress test"})
    revised=ask("Which campaign has the highest cost per registration?",**ctx)
    assert "Paid Social" in revised["text"]
    campaign=next(r for r in ws.snapshot("2025-04-07",None,True)["campaigns"] if r["campaign_id"]=="C02")
    assert f"{campaign['cost_per_registration']:,.2f}" in revised["text"]
    assert "Creator Partners" in ask("Which campaign has the highest cost per registration?",as_of="2025-04-07")["text"]


def test_cancel_context_change_and_idle_confirm(lab):
    ops,ws,ask=lab
    proposal=ask("Create a task for the weakest campaign")
    discarded=ask("Cancel",proposal)
    assert "no pending" in ask("Confirm",discarded)["text"]
    assert "no pending" in ask("Confirm",proposal,as_of="2025-04-07")["text"]
    assert "no pending" in ask("Confirm",proposal,campaign_ids=["C01"])["text"]
    assert ops.rows("tasks")==[]


def test_dates_undefined_filters_and_forecasts(lab):
    _,_,ask=lab
    assert "No campaigns" in ask("How many attendees?",campaign_ids=[])["text"]
    assert "after the selected snapshot" in ask("How many attendees on the first festival day?",as_of="2025-04-07")["text"]
    assert "date is invalid" in ask("How many registrations on 2025-02-30?")["text"]
    assert "no eligible denominator" in ask("Who has the highest cost per attendee?",as_of="2025-04-07")["text"]
    assert "not opened" in ask("Which campaign has the largest registration-to-attendance bottleneck?",as_of="2025-04-07")["text"]
    assert "unavailable" in ask("What's the budget?",campaign_ids=["C02"])["text"]
    assert "70%" in ask("What is the projected attendance if show-up conversion improves?")["text"]
    assert "0 to 100" in ask("What if show-up improves to 150%?")["text"]


def test_provider_failure_and_untrusted_provider_write_plan(lab,monkeypatch):
    ops,_,ask=lab
    monkeypatch.setenv("GROWTHOS_PROVIDER","ollama")
    monkeypatch.setenv("GROWTHOS_MODEL","test-model")
    def broken(*args): raise OSError("unavailable")
    monkeypatch.setattr(copilot,"_provider_plan",broken)
    reply=ask("How much did we spend?")
    assert "274,000" in reply["text"] and "provider unavailable" in reply["mode"]
    monkeypatch.setattr(copilot,"_provider_plan",lambda *args:("propose","cost_per_attendee",[],[],""))
    assert "pending" not in ask("How many visitors?")["state"]
    assert ops.rows("tasks")==[]


def test_flexible_provider_read_plan(lab,monkeypatch):
    _,_,ask=lab
    monkeypatch.setenv("GROWTHOS_PROVIDER","ollama")
    monkeypatch.setenv("GROWTHOS_MODEL","test-model")
    monkeypatch.setattr(copilot,"_provider_plan",lambda *args:("metric","spend",[],[],""))
    answer=ask("Give me the total promotional bill")
    assert answer["mode"]=="Ollama planner" and "274,000" in answer["text"]


def test_edits_validation_audit_and_credit(lab):
    ops,ws,ask=lab
    cid=ops.save_campaign({"name":"Campus route","owner":"Lead","start":"2025-04-01","deadline":"2025-04-12","budget":500,"target":25})
    ops.save_campaign({"name":"Route trial","description":"Sandbox campaign"},cid)
    ops.add_activity({"campaign_id":cid,"description":"Synthetic spend","date":"2025-04-11","spend":170,"clicks":4})
    ops.add_activity({"campaign_id":cid,"description":"Synthetic credit","date":"2025-04-12","spend":-20})
    assert "170.00" in ask("How much did we spend?",sandbox=True,campaign_ids=[cid],as_of="2025-04-11")["text"]
    assert "150.00" in ask("How much did we spend?",sandbox=True,campaign_ids=[cid])["text"]
    assert "350.00" in ask("What is the remaining budget?",sandbox=True,campaign_ids=[cid])["text"]
    with pytest.raises(ValueError): ops.add_activity({"campaign_id":"absent","description":"Invalid","date":"2025-04-12"})
    with pytest.raises(ValueError): ops.save_campaign({"budget":-1},cid)
    with pytest.raises(ValueError): ops.save_campaign({"budget":float("nan")},cid)
    with pytest.raises(ValueError): ops.save_campaign({"deadline":"2025-03-30"},cid)
    with pytest.raises(ValueError): ops.add_activity({"campaign_id":cid,"description":"Invalid","date":"2025-04-12","clicks":1.5})
    assert len(ops.rows("audit"))==4
    assert "Campus route" in ops.rows("audit")[-2]["changes"]
    assert Ops(ops.path).rows("campaigns")[0]["name"]=="Route trial"


def test_tasks_and_experiments(lab):
    ops,_,ask=lab
    tid=ops.save_task({"title":"Call campus lead","owner":"Mira","deadline":"2025-04-09","campaign_id":"C01","insight":"Low conversion","impact":"Review landing route"})
    assert tid in ask("Which tasks are overdue?")["text"]
    ops.save_task({"status":"Done"},tid)
    assert "0 matching" in ask("Which tasks are overdue?")["text"]
    data={"hypothesis":"Reminder lifts verified attendance","campaign_id":"C01","metric":"verified admission rate","control":"No reminder",
          "treatment":"One reminder","sample":"100 per arm","threshold":"5 pp","start":"2025-04-01","deadline":"2025-04-10","simulated":True}
    eid=ops.save_experiment(data)
    assert eid in ask("Which experiments are overdue?")["text"]
    with pytest.raises(ValueError): ops.save_experiment({"decision":"Scale"},eid)
    ops.save_experiment({"decision":"Change","results":"Synthetic, 0 pp","next_action":"Revise copy"},eid)
    assert "0 matching" in ask("Which experiments are overdue?")["text"]
    assert "simulated" in ask("Experiment results?")["text"]


def test_idempotent_concurrent_confirm(lab):
    ops,_,ask=lab
    draft=ask("Create a high priority task for the weakest campaign")["state"]["pending"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        ids=list(pool.map(lambda _:ops.confirm_task(draft["task"],draft["nonce"]),range(2)))
    assert ids[0]==ids[1] and len(ops.rows("tasks"))==1


@pytest.mark.parametrize("provider",["ollama","openai"])
def test_provider_wire_protocol_uses_aggregates_only(lab,monkeypatch,provider):
    import json
    from io import BytesIO
    monkeypatch.setenv("GROWTHOS_PROVIDER",provider)
    monkeypatch.setenv("GROWTHOS_MODEL","mock-model")
    monkeypatch.setenv("OPENAI_API_KEY","mock")
    monkeypatch.setenv("GEMINI_API_KEY","mock")
    calls=[]
    def fake(req,timeout):
        body=json.loads(req.data)
        calls.append(body)
        plan=json.dumps({"tool":"metric","metric":"spend","campaign_ids":["C02"],"dates":[],"order":""})
        if provider=="openai": response={"choices":[{"message":{"content":plan}}]}
        else: response={"message":{"content":plan}}
        return BytesIO(json.dumps(response).encode())
    monkeypatch.setattr(copilot,"urlopen",fake)
    result=lab[2]("Give me the promotional bill for the social buy.")
    request_text=json.dumps(calls)
    assert "93,000.00" in result["text"] and len(calls)==1 and "planner" in result["mode"]
    assert "2025-04-20" in request_text and "selected_catalog" in request_text
    assert "person_id" not in request_text and "274000" not in request_text


def test_unknown_campaign_and_anonymous_counts(lab):
    _,_,ask=lab
    assert "outside" in ask("Spend on Creator Partners",campaign_ids=["C02"])["text"]
    assert "could not match" in ask("Spend on campaign Jupiter")["text"]
    assert "Unique individuals cannot" in ask("How many people clicked?")["text"]
    assert "after the selected snapshot" in ask("Visitors on April 13, 2026?")["text"]


def test_recommend_action_and_owner_followups(lab):
    ops,_,ask=lab
    ctx={"as_of":"2025-04-07","sandbox":True}
    rank=ask("Which campaign has the highest cost per registration?",**ctx)
    diagnosis=ask("Why is it performing poorly?",rank,**ctx)
    action=ask("What action should we take?",diagnosis,**ctx)
    assert action["tool"]=="action" and "shorter sign-up form" in action["text"] and "Creator Partners" in action["text"]
    assert "Nisha Rao" in action["text"]
    alt=ask("What should we do next?",action,**ctx)
    assert alt["tool"]=="action" and "Nisha Rao" in alt["text"]
    who=ask("Who owns it?",alt,**ctx)
    assert "Nisha Rao" in who["text"] and "creator-content" in who["text"]
    ops.save_campaign({"name":"Creator Partners","owner":"New owner","description":"Trial objective","start":"2025-04-01","deadline":"2025-04-13"},"C03")
    changed=ask("What is its objective?",who,**ctx)
    assert "New owner" in changed["text"] and "Trial objective" in changed["text"]
    original=ask("Who owns Creator Partners?",as_of="2025-04-07")
    assert "Nisha Rao" in original["text"]



