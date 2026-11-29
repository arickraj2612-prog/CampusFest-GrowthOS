"""Extract a fresh bundle, verify every hash, and start the shipped entry point."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

from package import NAME, OUT
from summarize_gemini import parse_evidence, parse_recheck


def verify():
    if os.name=="nt":
        import psutil
    with tempfile.TemporaryDirectory(prefix="GrowthOS packaged review ",ignore_cleanup_errors=True) as directory:
        with ZipFile(OUT) as bundle:
            assert bundle.testzip() is None
            members=bundle.namelist()
            assert len(set(members))==len(members)
            assert all(name.startswith(NAME+"/") and ".." not in Path(name).parts for name in members)
            bundle.extractall(directory)
        project=Path(directory)/NAME
        manifest=(project/"SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
        assert sorted(name for name in members if name!=NAME+"/SHA256SUMS.txt")==sorted(
            NAME+"/"+line.split("  ",1)[1] for line in manifest)
        for line in manifest:
            digest,relative=line.split("  ",1)
            assert hashlib.sha256((project/relative).read_bytes()).hexdigest()==digest,relative
        published=(project/"docs/gemini_verification.json").read_bytes()
        result=parse_evidence(published)
        retest=(project/"docs/gemini_recheck.json").read_bytes()
        replay=parse_recheck(retest,published)
        ledger=(project/"docs/gemini_verification.md").read_text(encoding="utf-8")
        assert all(hashlib.sha256(raw).hexdigest() in ledger for raw in (published,retest))
        assert not (project/"data/local").exists()
        assert not (project/".env").exists()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",0))
            port=probe.getsockname()[1]
        args=["powershell","-NoProfile","-File","run.ps1","-Python",sys.executable,"-Port",str(port)] if os.name=="nt" else [sys.executable,"app.py","--port",str(port)]
        proc=subprocess.Popen(args,cwd=project,env={**os.environ,"GROWTHOS_PROVIDER":"offline"},
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        url=f"http://127.0.0.1:{port}"
        def post(action,params):
            request=Request(url+"/api/"+action,json.dumps(params).encode(),{"Content-Type":"application/json"})
            return json.load(urlopen(request,timeout=10))
        try:
            for _ in range(60):
                try:
                    with urlopen(url,timeout=.5) as response:
                        assert "CampusFest GrowthOS" in response.read().decode()
                    break
                except OSError:
                    if proc.poll() is not None:raise RuntimeError("Packaged launcher exited early")
                    time.sleep(.2)
            overview=post("snapshot",{"as_of":"2025-04-20"})["overview"]
            assert (overview["attendees"],overview["spend"])==(2050,274000)
            answer=post("chat",{"question":"How many external attendees visited on the first festival day?","as_of":"2025-04-20"})
            assert "1,430" in answer["text"],answer
            assert not post("records",{})["tasks"]
            assert post("simulate",{"params":post("boot",{})["presets"]["Base"]})["attendees"]==2724
            with urlopen(url+"/review",timeout=3) as response:assert "Creator Partners" in response.read().decode()
        finally:
            if os.name=="nt" and proc.poll() is None:
                for child in psutil.Process(proc.pid).children(recursive=True):
                    try:
                        child.terminate()
                    except psutil.NoSuchProcess:
                        pass
                if proc.poll() is None:
                    proc.terminate()
            elif proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=8)
        print(f"PASS {len(manifest)} payload hashes; validated original Gemini {result['passed_live']}/{result['required_live']} "
              f"and targeted {replay['passed_live']}/{replay['required_live']}; fresh extracted launcher, empty operations, "
              "original final metrics, day-one copilot, base simulator and reviewer route.")


if __name__=="__main__":
    verify()

