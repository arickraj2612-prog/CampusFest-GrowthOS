"""A server-rendered, keyboard-friendly path through the live reviewer workflow."""
from html import escape
from urllib.parse import urlencode

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#eff4f5;color:#193342;font:16px/1.45 'Segoe UI',Arial,sans-serif}
header{background:#143442;color:white;padding:22px 5%}header b{font-size:24px}header a{color:#bde8df;float:right;padding-top:6px}
main{display:block;max-width:1180px;margin:25px auto;padding:0 32px 30px}.line{color:#57717b;font-size:14px}h1{font-size:32px;line-height:1.12;margin:5px 0 14px}
h2{font-size:20px;margin:0 0 8px}p{margin:7px 0}.box,.filters,nav{background:white;border:1px solid #cedde0;padding:16px 20px;margin:12px 0}
nav{padding:0}nav a{color:#23544f;display:inline-block;padding:11px 19px;text-decoration:none}nav .on{background:#155e55;color:white}
.filters label{margin-right:14px}input,select,button{font:inherit;padding:5px 8px;border:1px solid #abc0c2;background:white}
button{background:#165f54;color:white;cursor:pointer}.kpis{width:100%;border-collapse:collapse;background:#def0e9}.kpis td{padding:12px 18px;width:25%}
.kpis strong{font-size:24px;display:block}.tab{width:100%;border-collapse:collapse}.tab td,.tab th{text-align:left;border-bottom:1px solid #dce6e8;padding:7px 8px;font-size:14px}
.tab th{color:#44616b;background:#f3f6f6}.answer{white-space:pre-wrap;font-size:15px;margin:6px 0 14px;padding:11px 15px;background:#f0f6f4;border-left:3px solid #298371}
.q{font-weight:600;margin:8px 0 0}.chip{color:#165b4f;background:#d9eee4;padding:3px 8px;display:inline-block}
.err{color:#8a391d;background:#fff1de;padding:8px}input.long{width:72%}small{color:#4a6671}
"""


def e(v):
    return escape(str(v), quote=True)


def number(v):
    return "—" if v is None else f"{v:,.0f}"


def cash(v):
    return "—" if v is None else f"₹{v:,.2f}"


def table(cols, rows):
    if not rows:
        return "<p>No records for this selection.</p>"
    return '<table class="tab"><thead><tr>' + "".join("<th>"+e(c)+"</th>" for c in cols) + "</tr></thead><tbody>" + "".join(
        "<tr>"+"".join("<td>"+e(v)+"</td>" for v in r)+"</tr>" for r in rows)+"</tbody></table>"


def select(name, values, current):
    return '<select id="'+name+'" name="'+name+'">'+"".join(
        '<option value="'+e(k)+'"'+(" selected" if k==current else "")+'>'+e(v)+'</option>' for k,v in values)+'</select>'


def render(service, state, args, method):
    view=args.get("view",state.get("view","Performance"))
    views=("Performance","Copilot","Tasks","Activity")
    view=view if view in views else views[0]
    ctx=state.setdefault("context",{"as_of":"2025-04-07","campaign_ids":None,"sandbox":False})
    error=""
    try:
        if method=="POST":
            action=args.get("action","")
            if action=="context":
                newday=args["date"]
                if newday not in ("2025-04-07","2025-04-12","2025-04-13","2025-04-20"):
                    raise ValueError("Choose an available review date.")
                new={"as_of":newday,"campaign_ids":None,"sandbox":args.get("sandbox")=="1"}
                if new!=ctx:
                    state.pop("conversation",None)
                    state["messages"]=[]
                ctx=state["context"]=new
            elif action=="ask":
                question=args["question"].strip()
                if not question:raise ValueError("Enter a question.")
                reply=service.dispatch("chat",dict(ctx,question=question,conversation=state.get("conversation")))
                state["conversation"]=reply["conversation"]
                state.setdefault("messages",[]).append((question,reply["text"],reply["mode"]))
                view="Copilot"
            elif action=="activity":
                rec={"date":ctx["as_of"],"campaign_id":args["campaign"],"spend":args["amount"],"description":args["reason"]}
                aid=service.ops.add_activity(rec)
                state["notice"]="Saved sandbox entry "+aid+". Select Include sandbox activity to inspect it."
                view="Activity"
    except (ValueError,KeyError,TypeError) as err:
        error=str(err)
    state["view"]=view
    data=service.ws.snapshot(ctx["as_of"],None,ctx["sandbox"])
    o,rows=data["overview"],data["campaigns"]
    body=""
    if view=="Performance":
        metrics=[("Verified attendees",number(o["attendees"])),("Unique registrations",number(o["registrations"])),("Net marketing spend",cash(o["spend"])),("Final forecast",number(o["forecast"]))]
        body='<table class="kpis"><tr>'+''.join('<td>'+e(k)+'<strong>'+e(v)+'</strong></td>' for k,v in metrics)+'</tr></table>'
        ranked=sorted(rows,key=lambda r:(r["cost_per_registration"] is None,-(r["cost_per_registration"] or 0)))
        body+='<div class="box"><h2>Where is acquisition expensive?</h2><p>Campaigns ranked by signed spend per unique external registrant.</p>'+table(["Campaign","Net spend","Identified","Registered","Confirmed","Admitted","₹ / registrant"],[
        [r["name"],cash(r["spend"]),number(r["identified"]),number(r["registrations"]),number(r["confirmed"]),number(r["attendees"]),cash(r["cost_per_registration"])] for r in ranked])+'</div>'
        body+='<div class="box"><h2>Decision to investigate</h2><p>Compare the highest-cost campaign with a peer. Ask the copilot for its funnel evidence, then preview a task for the team.</p></div>'
    elif view=="Copilot":
        msgs=state.get("messages",[])
        body='<div class="box"><h2>Growth analyst</h2><p class="line">'+e(service.dispatch("boot",{})["provider"])+'. Queries use the selected date and current data.</p>'
        for q,a,mode in msgs[-2:]:
            body+='<p class="q">'+e(q)+'</p><div class="answer">'+e(a)+'</div>'
        body+='<form method="post" action="/review"><input type="hidden" name="action" value="ask"><label for="question">Question or confirmation</label><br><input class="long" id="question" name="question" required maxlength="2200"> <button id="askSubmit">Ask analyst</button></form></div>'
    elif view=="Tasks":
        tasks=service.ops.rows("tasks")
        body='<div class="box"><h2>Saved execution tasks</h2>'+table(["ID","Task","Owner","Due","Priority","Status"],[[t[k] for k in ("id","title","owner","deadline","priority","status")] for t in tasks])+'</div>'
        for t in tasks[-2:]:
            body+='<div class="box"><h2>'+e(t["title"])+'</h2><p>'+e(t["insight"])+'</p></div>'
    else:
        body='<div class="box"><h2>Record a sandbox spend adjustment</h2><p>Entries use the selected date. Enter a negative amount for a credit.</p><form method="post" action="/review"><input type="hidden" name="action" value="activity"><p><label>Campaign '+select("campaign",[(r["campaign_id"],r["name"]) for r in rows],"C02")+'</label> <label>Amount (₹) <input id="amount" type="number" step=".01" name="amount" required></label></p><p><label>Reason <input id="reason" class="long" name="reason" required maxlength="500"></label></p><button id="activitySubmit">Save entry</button></form></div>'
        body+='<div class="box"><h2>Activity ledger</h2>'+table(["ID","Campaign","Date","Spend (₹)","Description"],[[r["id"],r["campaign_id"],r["date"],cash(r["spend"]),r["description"]] for r in service.ops.rows("activity")])+'</div>'
    nav='<nav>'+''.join('<a id="nav'+v+'" class="'+("on" if v==view else "")+'" href="/review?'+urlencode({"view":v})+'">'+v+'</a>' for v in views)+'</nav>'
    filters='<form class="filters" method="post" action="/review"><input type="hidden" name="action" value="context"><label>As of '+select("date",[(d,d) for d in ("2025-04-07","2025-04-12","2025-04-13","2025-04-20")],ctx["as_of"])+' IST</label><label><input id="sandbox" type="checkbox" name="sandbox" value="1"'+(" checked" if ctx["sandbox"] else "")+'> Include sandbox activity</label><button id="apply">Apply</button></form>'
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="X-UA-Compatible" content="IE=edge"><title>CampusFest GrowthOS · Reviewer workflow</title><style>'+STYLE+'</style></head><body><header><a href="/">Full workspace</a><b>CampusFest GrowthOS</b></header><main><p class="line">CampusFest 2025 &nbsp; / &nbsp; Reviewer workflow</p><h1>'+view+'</h1>'+filters+nav+('<p class="err">'+e(error)+'</p>' if error else '')+('<p class="chip">'+e(state.pop("notice"))+'</p>' if "notice" in state else '')+body+'</main></body></html>')

