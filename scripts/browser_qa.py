"""Exercise the real UI and save live screenshots using installed JavaFX WebKit (Java 8u333 tested)."""
import argparse
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Browser:
    def __init__(self, java, classes, url, output):
        self.output = output
        self.process = subprocess.Popen([str(java), "-Dprism.order=sw", "-cp", str(classes), "BrowserCapture",url],
                                        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")

    def command(self, operation, value):
        self.process.stdin.write(operation+" "+base64.b64encode(value.encode()).decode()+"\n")
        self.process.stdin.flush()
        response=self.process.stdout.readline().rstrip("\r\n")
        if not response.startswith("OK "):
            raise RuntimeError(response or "WebKit bridge closed")
        return base64.b64decode(response[3:]).decode()

    def js(self, expression):
        return self.command("eval",expression)

    def wait(self, predicate, description):
        limit=time.monotonic()+15
        while time.monotonic()<limit:
            try:
                if self.js("Boolean("+predicate+")")=="true":
                    print("PASS",description,flush=True)
                    return
            except RuntimeError:
                pass
            time.sleep(.12)
        raise AssertionError(description+"\n"+self.js("document.body.innerText").encode("ascii","backslashreplace").decode()[-3200:])

    def nav(self, page, selector):
        self.js(f"document.querySelector('[data-page=\"{page}\"]').click(); window.scrollTo(0,0)")
        self.wait(f"document.querySelector({json.dumps(selector)})","navigate "+str(page))

    def ask(self, question, contains):
        self.js("document.getElementById('question').value="+json.dumps(question)+";document.querySelector('#ask button').click()")
        self.wait("document.querySelector('#thread .bubble:last-child:not(.user)')?.innerText.includes("+json.dumps(contains)+")",
                  "analyst "+question)

    def shot(self, name, scroll="window.scrollTo(0,0)"):
        self.js(scroll)
        time.sleep(.18)
        self.command("image",str(self.output/(name+".png")))

    def close(self):
        try:
            self.process.stdin.write("quit\n")
            self.process.stdin.flush()
            self.process.wait(timeout=8)
        except (OSError,subprocess.TimeoutExpired):
            self.process.kill()


def start_app(port, database):
    url=f"http://127.0.0.1:{port}"
    proc=subprocess.Popen([sys.executable,"app.py","--operations",str(database),"--port",str(port)],cwd=ROOT,
                          stdout=subprocess.DEVNULL, stderr=sys.stderr)
    for _ in range(100):
        if proc.poll() is not None: raise RuntimeError("App failed to start")
        try:
            with urllib.request.urlopen(url,timeout=.5):
                return proc,url
        except OSError:
            time.sleep(.1)
    proc.terminate()
    raise TimeoutError("App readiness timeout")


def workflow(b):
    q=lambda s:"document.querySelector("+json.dumps(s)+")"
    def field(selector, value, action="change"):
        b.js(f"{q(selector)}.value={json.dumps(value)};{q(selector)}.dispatchEvent(new Event('{action}',{{bubbles:true}}))")
    def has(text):
        return "document.body.innerText.includes("+json.dumps(text)+")"
    def last_chat():
        return "document.querySelector('#thread .bubble:last-child').scrollIntoView({block:'center'})"

    b.wait("document.querySelector('#view .hero')","initial dashboard rendered")
    b.wait(q('#date')+".value==='2025-04-07'","pre-event snapshot")
    b.shot("01-overview")
    b.nav(1,"#focus")
    field("#sort","cost_per_registration")
    b.wait("document.querySelector('tbody tr td')?.innerText==='Creator Partners'","sort by cost per registration")
    field("#focus","C03")
    b.wait("document.querySelector('#campaignTrend svg') && document.querySelector('#focus').value==='C03'","drill-down and trend")
    b.shot("02-campaign-comparison")
    b.nav(5,"#ask")
    rank="Which campaign has the highest cost per registration?"
    b.ask(rank,"Creator Partners")
    b.ask("Why is it performing poorly?","Creator Partners")
    b.shot("03-copilot-diagnosis",last_chat())
    b.ask("What action should we take?","Creator Partners")
    b.ask("Create a high-priority task to investigate this.","Task preview")
    b.shot("04-task-preview",last_chat())
    b.ask("Confirm","Saved task")
    b.nav(4,"#recordform")
    b.wait("document.querySelector('tbody')?.innerText.includes('Creator Partners')","confirmed task in execution register")
    first_task=b.js("document.querySelector('#editRecord option:nth-child(2)').value")
    field("#editRecord",first_task)
    b.wait(q('[name="title"]')+".value.includes('Creator Partners')","open saved task and inspect supporting evidence")
    b.shot("05-saved-task")
    b.nav(3,"#recordform")
    b.js(q('[data-kind="activity"]')+".click()")
    b.wait(q('[name="spend"]'),"activity entry form")
    for name,value in [("campaign_id","C02"),("date","2025-04-07"),("spend","40000"),("description","Simulated paid-social invoice for the reviewer scenario")]:
        field(f'#recordform [name="{name}"]',value)
    b.js(q('#recordform button[type="submit"]')+".click()")
    b.wait(q("#message")+"?.innerText.includes('Saved')","persist simulated marketing invoice")
    b.js(q("#sandbox")+".click()")
    b.nav(0,".hero")
    b.wait(q("#mode")+".innerText==='Sandbox overlay'","sandbox label")
    b.wait(has("2,92,900"),"portfolio spend updates by INR 40,000")
    b.shot("06-updated-budget")
    b.nav(5,"#ask")
    b.ask(rank,"Paid Social")
    b.shot("07-updated-ranking")
    b.ask("What was the weather during the festival?","Insufficient evidence")
    b.shot("08-unknown-question",last_chat())
    b.js(q("#sandbox")+".click()")
    b.js(q("#final")+".click()")
    b.nav(0,".hero")
    b.wait(has("2,050"),"final metric after date change")
    b.shot("09-final-attendance")
    b.js(q("details.filter summary")+".click()")
    b.js(q("#noIds")+".click()")
    b.wait("document.querySelector('.hero strong')?.innerText==='0'","empty campaign filter")
    b.js(q("#allIds")+".click();"+q("details.filter summary")+".click()")
    b.wait(has("2,050"),"restore full scope")
    b.nav(2,"#preset")
    b.wait(q("#simout")+".innerText.includes('2,724')","Bengaluru base")
    field("#preset","Stretch")
    b.wait(q("#simout")+".innerText.includes('3,200')","Bengaluru stretch and capacity")
    b.shot("10-growth-simulator","document.getElementById('simout').scrollIntoView({block:'end'})")
    field('[data-param="budget"]',"1000","input")
    b.wait(q("#simout")+".innerText.includes('exceed')","budget validation")
    b.nav(6,".panel")
    b.wait(has("Counting attendance"),"methodology view")
    # Exercise each persistent management form on the same isolated evaluation database.
    def fill(values):
        for k,v in values.items():
            field('#recordform [name="'+k+'"]',v)
    def save(expect):
        b.js(q('#recordform button[type="submit"]')+".click()")
        b.wait("document.querySelector('tbody')?.innerText.includes("+json.dumps(expect)+")",
               "saved record "+expect)
    b.nav(3,"#recordform")
    fill(dict(name="Browser campus pilot",owner="Growth coordinator",budget="3500",target="40"))
    save("Browser campus pilot")
    campaign=b.js("Array.from(document.querySelectorAll('#editRecord option')).find(o=>o.text==='Browser campus pilot').value")
    field("#editRecord",campaign)
    b.wait(q('[name="owner"]')+".value==='Growth coordinator'","campaign editing")
    fill(dict(name="Campus pilot revised",description="Co-host a club briefing",status="Paused",budget="4500"))
    save("Campus pilot revised")
    field("#editRecord","C02")
    b.wait(q('[name="name"]')+".value==='Paid Social'","historical campaign planning override")
    fill(dict(name="Paid Social local plan",budget="90000",target="410"))
    save("Paid Social local plan")
    b.nav(4,"#recordform")
    fill(dict(title="Confirm club owner",campaign_id=campaign,owner="Growth coordinator",priority="Medium",deadline="2025-04-24"))
    save("Confirm club owner")
    tid=b.js("Array.from(document.querySelectorAll('#editRecord option')).find(o=>o.text==='Confirm club owner').value")
    field("#editRecord",tid)
    b.wait(q('[name="title"]')+".value==='Confirm club owner'","manual task editing")
    fill(dict(status="Done",title="Club owner confirmed"))
    save("Club owner confirmed")
    field("#recordstatus","Done")
    b.wait("document.querySelector('tbody')?.innerText.includes('Club owner confirmed') && !document.querySelector('tbody')?.innerText.includes('Creator Partners')","completed task filter")
    b.js(q('[data-kind="experiments"]')+".click()")
    b.wait(q('[name="hypothesis"]'),"experiment editor")
    fill(dict(hypothesis="Shorter sign-up improves arrival rate",campaign_id="C03",metric="Verified arrival rate",
              control="Existing form",treatment="Short form",sample="400 registrations",threshold="5pp lift",start="2025-04-01",deadline="2025-04-13"))
    save("Shorter sign-up improves arrival rate")
    eid=b.js("Array.from(document.querySelectorAll('#editRecord option')).find(o=>o.text==='Shorter sign-up improves arrival rate').value")
    field("#editRecord",eid)
    b.wait(q('[name="metric"]')+".value==='Verified arrival rate'","experiment editing")
    fill(dict(results="Illustrative 48% versus 54%",decision="Scale",next_action="Repeat within another campus",simulated="1"))
    save("Illustrative 48% versus 54%")
    b.wait("document.querySelector('tbody')?.innerText.includes('Scale') && document.querySelector('tbody')?.innerText.includes('Simulated')","experiment provenance and decision")


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--javafx-home",type=Path,default=os.getenv("JAVAFX_HOME",r"C:\Program Files\Java\jre1.8.0_333"))
    args.add_argument("--javac",type=Path,default=shutil.which("javac") or r"C:\Program Files\JetBrains\PyCharm 2026.1.2\jbr\bin\javac.exe")
    args.add_argument("--output",type=Path,default=ROOT/"submission"/"screenshots"/"workspace")
    a=args.parse_args()
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    jre=a.javafx_home
    java=jre/"bin"/("java.exe" if os.name=="nt" else "java")
    jar=jre/"lib"/"ext"/"jfxrt.jar"
    if not java.is_file() or not jar.is_file() or not a.javac.is_file():
        raise SystemExit("Provide --javafx-home for a Java 8 runtime with WebKit and --javac for JDK 11 or newer.")
    with tempfile.TemporaryDirectory(prefix="growthos-browser-") as d:
        tmp=Path(d)
        subprocess.run([str(a.javac),"--release","8","-Xlint:-options","-cp",str(jar),"-d",str(tmp),str(ROOT/"scripts"/"BrowserCapture.java")],check=True)
        with socket.socket() as reserve:
            reserve.bind(("127.0.0.1",0))
            port=reserve.getsockname()[1]
        db=tmp/"browser-test.sqlite"
        server,url=start_app(port,db)
        browser=Browser(java,tmp,url,output)
        try:
            workflow(browser)
        finally:
            browser.close()
            server.terminate()
            server.wait(timeout=8)
        server,url=start_app(port,db)
        browser=Browser(java,tmp,url,output)
        try:
            browser.wait("document.querySelector('.hero')","fresh browser after real process restart")
            browser.nav(4,"#recordform")
            browser.wait("document.querySelector('tbody')?.innerText.includes('Creator Partners')","task persisted across restart")
            browser.shot("11-persistence")
        finally:
            browser.close()
            server.terminate()
            server.wait(timeout=8)
    print("PASS primary WebKit browser workflow",flush=True)


if __name__=="__main__":
    main()

