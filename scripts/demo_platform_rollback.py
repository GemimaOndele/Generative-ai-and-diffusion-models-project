"""Local version rollback of the synthetic API, not a production deployment."""
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

STABLE="d04129f00049f5e895d6875b6643e5f368f46728"
CANDIDATE="51649e0cf6669a89f8a013384f7bfc9d70b9280f"

def request(path,token=None,body=None):
    con=http.client.HTTPConnection("127.0.0.1",8765,timeout=3)
    headers={"Host":"127.0.0.1:8765"}
    if token: headers["Authorization"]="Bearer "+token
    if body is not None:
        headers["Content-Type"]="application/json"
        body=json.dumps(body)
    try:
        con.request("POST" if body else "GET",path,body=body,headers=headers)
        resp=con.getresponse()
        return resp.status,resp.read()
    finally:con.close()

def stage(root,sha):
    path=root/sha
    path.mkdir()
    # Git object comes from the same authorized repository; no remote URL accepted.
    subprocess.run(["git","archive","--format=tar","--output",str(root/"version.tar"),sha],check=True)
    shutil.unpack_archive(str(root/"version.tar"),str(path))
    (root/"version.tar").unlink()
    return path

def run_version(path,state,root,expected_panel,action=None,old_token=None):
    credentials_root=root/("session-"+path.name[:8]+"-"+str(time.monotonic_ns()))
    credentials_root.mkdir(mode=0o700)
    env={**os.environ,"PYTHONPATH":str(path/"src"),"TMPDIR":str(credentials_root),"PYTHONUNBUFFERED":"1"}
    # A healthy prior process must not be mistaken for this newly launched version.
    try:
        request("/healthz")
    except OSError:
        pass
    else:
        raise RuntimeError("local demo port already in use")
    started=time.perf_counter()
    proc=subprocess.Popen([sys.executable,"-u","-m","rcs.demo_api","--state-dir",str(state)],cwd=path,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+15
        tokens=None
        while time.monotonic()<deadline:
            if proc.poll() is not None:raise RuntimeError("version process exited")
            files=list(credentials_root.glob("rcs-demo-*/tokens.json"))
            if files:
                try:
                    candidate=json.loads(files[0].read_text())
                    if request("/readyz")[0]==200:
                        tokens=candidate
                        break
                except (OSError,ValueError):
                    pass
            time.sleep(.1)
        if tokens is None:raise RuntimeError("readiness timeout")
        ready_ms=round((time.perf_counter()-started)*1000,3)
        html_status,html=request("/")
        assert html_status==200 and (b'id="trace-panel"' in html)==expected_panel
        if old_token:assert request("/api/tasks",old_token)[0]==401
        if action:
            role,verb=action
            code,_=request("/api/advance",tokens[role],{"resource_id":"DEMO-INCIDENT","action":verb})
            assert code==200
        code,raw=request("/api/tasks",tokens["biomedical_technician"])
        assert code==200
        incident=next(x for x in json.loads(raw)["tasks"] if x["resource_id"]=="DEMO-INCIDENT")
        return {"sha":path.name,"health":request("/healthz")[0],"ready":request("/readyz")[0],
                "trace_panel":expected_panel,"incident_state":incident["state"],"startup_ready_ms":ready_ms,
                "previous_session_revoked":old_token is not None},tokens["biomedical_technician"]
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
        shutil.rmtree(credentials_root)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);state=root/"state"
        stable=stage(root,STABLE);candidate=stage(root,CANDIDATE)
        a,t=run_version(stable,state,root,False,("operator","report"))
        b,t=run_version(candidate,state,root,True,("biomedical_technician","qualify"),t)
        c,_=run_version(stable,state,root,False,None,t)
        assert [x["incident_state"] for x in (a,b,c)]==["reported","qualified","qualified"]
        report={"scope":"local_synthetic_business_api_version_rollback","decision":"PASS",
                "versions":[a,b,c],"limitations":"Previously tested PR versions, same SQLite schema, no migration or LLM, no production SLA; startup time includes polling."}
        out=Path("artifacts/rcs-platform-rollback");out.mkdir(parents=True,exist_ok=True)
        (out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps(report))

if __name__=="__main__":main()
