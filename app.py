"""Local, single-user reviewer application. Start with python app.py."""
import argparse
import json
import math
import mimetypes
import os
import threading
import uuid
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.cookies import SimpleCookie

from src.workspace import Workspace, ROOT, HISTORY
from src.ops import Ops
from src.copilot import answer, provider_status
from src.strategy import presets, simulate, BETS
from src import reviewer

STATIC = ROOT / "ui"


class Service:
    def __init__(self, db, history=HISTORY):
        db.parent.mkdir(parents=True, exist_ok=True)
        temp = Workspace(None, history)
        catalog = temp.historical("2025-04-20", None)["campaigns"]
        self.ops = Ops(str(db), campaign_ids=[str(r["campaign_id"]) for r in catalog])
        self.ws = Workspace(self.ops, history)
        self.conversations = {}
        self.review_sessions = {}
        self.lock = threading.RLock()

    def dispatch(self, action, data):
        day = date.fromisoformat(data.get("as_of", "2025-04-07"))
        ids = data.get("campaign_ids")
        if ids is not None and (not isinstance(ids, list) or not all(isinstance(i,str) for i in ids)):
            raise ValueError("Choose campaign IDs from the filter.")
        sandbox = data.get("sandbox", False) is True
        def read(at, selected):
            return self.ws.snapshot(at, selected, sandbox)
        if action == "boot":
            return {"catalog": self.ws.catalog(), "history":self.ws.history.is_file(),
                    "source_campaigns":self.ws.historical(day.isoformat(),None)["campaigns"],
                    "presets":presets(), "bets":BETS,"provider":provider_status()}
        if action == "snapshot":
            result = read(day.isoformat(), ids)
            trend = []
            for offset in range(6, -1, -1):
                at = day - timedelta(days=offset)
                if at >= date(2025,1,15):
                    trend.append({"date":str(at), **read(str(at),ids)["overview"]})
            result["trend"] = trend
            return result
        if action == "simulate":
            return simulate(**data["params"])
        if action == "records":
            return {k:self.ops.rows(k) for k in ("campaigns","tasks","experiments","activity","audit")}
        if action == "save":
            kind = data["kind"]
            record = data["record"]
            methods = {"campaigns":self.ops.save_campaign, "experiments":self.ops.save_experiment,
                       "tasks":self.ops.save_task}
            if kind == "activity":
                rid = self.ops.add_activity(record)
            elif kind in methods:
                rid = methods[kind](record, data.get("id") or None)
            else:
                raise ValueError("Choose a supported record type.")
            return {"id":rid}
        if action == "chat":
            with self.lock:
                session = data.get("conversation")
                if session not in self.conversations:
                    session = uuid.uuid4().hex
                context = {"as_of":str(day),"campaign_ids":ids,"sandbox":sandbox}
                prior_ctx, state = self.conversations.get(session, (None,{}))
                if prior_ctx != context:
                    state = {}
                response = answer(str(data["question"])[:2500],state,context,self.ops,read)
                self.conversations[session] = (context,response["state"])
                return {k:v for k,v in response.items() if k!="state"} | {"conversation":session}
        raise ValueError("Unknown operation.")


def json_safe(value):
    if isinstance(value, dict):
        return {str(k):json_safe(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):
        return [json_safe(x) for x in value]
    if isinstance(value,float) and not math.isfinite(value):
        return None
    return value


class Handler(BaseHTTPRequestHandler):
    def review_page(self, method):
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        token = cookies["review"].value if "review" in cookies else ""
        sessions = self.server.service.review_sessions
        if token not in sessions:
            token = uuid.uuid4().hex
            sessions[token] = {"form_token": uuid.uuid4().hex}
        state = sessions[token]
        if method == "POST":
            length = int(self.headers.get("Content-Length", 0))
            if length > 18000 or length < 0:
                self.send_error(400)
                return
            query = self.rfile.read(length).decode("utf-8")
        else:
            query = urlsplit(self.path).query
        args = {k:v[-1] for k,v in parse_qs(query).items()}
        if method == "POST":
            if args.get("form_token") != state["form_token"]:
                self.send_error(409, "Refresh the review page before submitting the form again")
                return
            state["form_token"] = uuid.uuid4().hex
        html = reviewer.render(self.server.service,state,args,method)
        html = html.replace('action="/review">','action="/review"><input type="hidden" name="form_token" value="'+state["form_token"]+'">')
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Set-Cookie", f"review={token}; HttpOnly; SameSite=Strict; Path=/review")
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def respond(self,status,body,ctype):
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        name = urlsplit(self.path).path
        if name == "/review":
            self.review_page("GET")
            return
        files = {"/":"index.html","/app.js":"app.js","/style.css":"style.css"}
        if name not in files:
            self.send_error(404)
            return
        file = STATIC/files[name]
        self.respond(200,file.read_bytes(),mimetypes.guess_type(file)[0]+"; charset=utf-8")

    def do_POST(self):
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            self.send_error(403)
            return
        if urlsplit(self.path).path == "/review":
            self.review_page("POST")
            return
        try:
            length = int(self.headers.get("Content-Length",0))
            if length < 1 or length > 100000 or self.headers.get_content_type()!="application/json":
                raise ValueError("Expected a small JSON request.")
            args = json.loads(self.rfile.read(length))
            result = self.server.service.dispatch(urlsplit(self.path).path.removeprefix("/api/"),args)
            self.respond(200,json.dumps(json_safe(result),allow_nan=False,default=str).encode(),"application/json")
        except (ValueError,KeyError,TypeError) as err:
            self.respond(400,json.dumps({"error":str(err)}).encode(),"application/json")
        except Exception:
            import traceback
            traceback.print_exc()
            self.respond(500,b'{"error":"Request failed. See the local terminal for details."}',"application/json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8501)
    parser.add_argument("--operations",type=Path,default=ROOT/"data/local/operations.sqlite")
    args = parser.parse_args()
    if not HISTORY.is_file():
        from src.metrics import RAW, ingest
        if not RAW.is_file():
            parser.error("The attendee workbook is missing from data/raw. Extract the complete package before launch.")
        ingest(RAW, HISTORY)
    server = ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    server.service = Service(args.operations)
    print(f"CampusFest GrowthOS  http://127.0.0.1:{args.port}",flush=True)
    server.serve_forever()

