"""Exercise the local product in Chrome via DevTools. Optional screenshots are taken from the actual page."""
import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parents[1]


class Page:
    def __init__(self, ws, shots):
        self.ws, self.shots, self.count = ws, shots, 0

    def command(self, method, params=None):
        self.count += 1
        self.ws.send(json.dumps({"id": self.count,"method": method,"params": params or {}}))
        while True:
            msg=json.loads(self.ws.recv(timeout=15))
            if msg.get("id")==self.count:
                if "error" in msg:
                    raise AssertionError(msg["error"])
                return msg.get("result",{})

    def js(self, code):
        data=self.command("Runtime.evaluate",{"expression":code,"returnByValue":True,"awaitPromise":True})
        if "exceptionDetails" in data: raise AssertionError(data["exceptionDetails"])
        return data["result"].get("value")

    def wait(self, code):
        until=time.monotonic()+15
        while time.monotonic()<until:
            if self.js(code):return
            time.sleep(.12)
        raise AssertionError(code+" timed out\n"+str(self.js("document.body?.innerText"))[-2500:])

    def nav(self, index, selector):
        self.js(f"document.querySelector('[data-page=\"{index}\"]').click()")
        self.wait(f"!!document.querySelector({json.dumps(selector)})")

    def shot(self, name, selector=None):
        if not self.shots:return
        self.js(f"document.querySelector({json.dumps(selector)}).scrollIntoView({{block:'center'}})" if selector else "window.scrollTo(0,0)")
        dest=self.shots/(name+".png")
        dest.write_bytes(base64.b64decode(self.command("Page.captureScreenshot",{"format":"png"})["data"]))

    def ask(self, msg):
        n=self.js("document.querySelectorAll('.bubble').length")
        self.js("document.getElementById('question').value="+json.dumps(msg)+";document.getElementById('ask').requestSubmit()")
        self.wait(f"document.querySelectorAll('.bubble').length>={n+2} && !document.getElementById('question').disabled")
        return self.js("document.querySelector('.bubble:last-child').innerText")


def run(shots=None):
    from socket import socket
    chrome=os.environ.get("CHROME_PATH") or shutil.which("google-chrome") or shutil.which("chromium") or "C:/Program Files/Google/Chrome/Application/chrome.exe"
    if shots:shots.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        d=Path(folder)
        with socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        def start():
            return subprocess.Popen([sys.executable,str(ROOT/"app.py"),"--operations",str(d/"ops.sqlite"),"--port",str(port)],cwd=ROOT,stdout=subprocess.DEVNULL)
        def ready():
            for _ in range(60):
                try:
                    with urlopen(f"http://127.0.0.1:{port}",timeout=1):return
                except OSError:time.sleep(.2)
            raise AssertionError("Application failed to start")
        server=start()
        browser=None
        try:
            ready()
            args=[chrome,"--headless=new","--disable-gpu","--in-process-gpu","--disable-software-rasterizer","--no-first-run","--no-default-browser-check","--user-data-dir="+str(d/"browser"),"--remote-debugging-port=0","about:blank"]
            browser=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            marker=d/"browser/DevToolsActivePort"
            for _ in range(60):
                if marker.is_file():break
                time.sleep(.2)
            debug=marker.read_text().splitlines()[0]
            pages=json.load(urlopen("http://127.0.0.1:"+debug+"/json/list",timeout=4))
            with connect(pages[0]["webSocketDebuggerUrl"],max_size=16_000_000,proxy=None) as ws:
                p=Page(ws,shots)
                p.command("Emulation.setDeviceMetricsOverride",{"width":1440,"height":1000,"deviceScaleFactor":1,"mobile":False})
                url=f"http://127.0.0.1:{port}/"
                p.command("Page.navigate",{"url":url})
                p.wait("document.querySelector('.hero strong')?.innerText==='0'")
                p.shot("01-april-07-overview")
                p.nav(1,"#focus")
                p.wait("!!document.querySelector('#campaignTrend svg')")
                p.shot("02-campaign-comparison")
                p.nav(5,"#ask")
                question="Which campaign has the highest cost per registration?"
                before=p.ask(question)
                assert "INR" in before or "₹" in before,before
                diagnosis=p.ask("Why is it performing poorly?")
                assert len(diagnosis)>130,diagnosis
                proposal=p.ask("Create a high-priority task to investigate this.")
                assert "confirm" in proposal.lower(),proposal
                p.shot("03-copilot-proposal","#thread .bubble:last-child")
                saved=p.ask("Confirm")
                assert "T-" in saved,saved
                p.nav(4,"#recordform")
                assert "Investigate" in p.js("document.getElementById('view').innerText")
                p.shot("04-saved-task")
                p.nav(3,"#recordform")
                p.js("document.querySelector('[data-kind=activity]').click()")
                p.wait("!!document.querySelector('[name=spend]')")
                p.js("document.querySelector('[name=campaign_id]').value='C02';document.querySelector('[name=spend]').value=40000;document.querySelector('[name=description]').value='Simulated paid invoice for workflow verification';document.querySelector('#recordform').requestSubmit()")
                p.wait("document.getElementById('message').innerText.includes('Saved A-')")
                p.js("document.getElementById('sandbox').click()")
                p.nav(0,".hero")
                assert "2,92,900" in p.js("document.getElementById('view').innerText")
                p.shot("05-sandbox-overview")
                p.nav(5,"#ask")
                after=p.ask(question)
                assert before!=after and "Paid Social" in after,(before,after)
                p.shot("06-updated-copilot")
                unknown=p.ask("What was the weather during the festival?")
                p.shot("07-unknown-response","#thread .bubble:last-child")
                assert any(k in unknown.lower() for k in ("insufficient","unavailable","cannot","does not")),unknown
                p.nav(2,"#simout")
                p.wait("document.getElementById('simout').innerText.includes('2,724')")
                p.shot("08-simulator")
                p.js("document.querySelector('[data-param=budget]').value=100;document.querySelector('[data-param=budget]').dispatchEvent(new Event('input'))")
                p.wait("!!document.querySelector('#simout .err')")
                p.js("document.getElementById('sandbox').click()")
                p.nav(0,".hero")
                p.js("document.getElementById('final').click()")
                p.wait("document.querySelector('.hero strong')?.innerText==='2,050'")
                p.shot("09-final-results")
                p.js("document.getElementById('noIds').click()")
                p.wait("document.querySelector('.hero strong')?.innerText==='0'")
                server.terminate();server.wait(timeout=6)
                server=start();ready()
                p.command("Page.navigate",{"url":url})
                p.wait("!!document.querySelector('.hero')")
                p.nav(4,"#recordform")
                assert "Investigate" in p.js("document.getElementById('view').innerText")
                print(json.dumps({"status":"PASS","before":before,"after":after,"confirmation":saved,"uncertainty":unknown},ensure_ascii=True))
        finally:
            server.terminate();server.wait(timeout=8)
            if browser and browser.poll() is None:
                browser.terminate();browser.wait(timeout=8)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--screenshots",type=Path)
    run(parser.parse_args().screenshots)

