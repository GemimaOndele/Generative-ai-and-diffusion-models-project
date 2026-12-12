"""Bounded real HTTP load test of the synthetic local business API.

Own temporary server and database only; never accepts a remote URL.
No model inference, patient data or paid service. The single-threaded WSGI
server is the current demo, not a production-capacity claim.
"""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from math import ceil
from pathlib import Path
import platform
import sys
import tempfile
import threading
import time
from wsgiref.simple_server import make_server

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.access_policy import Role
from rcs.demo_api import make_app, make_credentials, QuietHandler
from rcs.demo_persistence import SQLiteDemoWorkflow


def run():
    with tempfile.TemporaryDirectory() as root:
        store=SQLiteDemoWorkflow(root)
        tokens, identities=make_credentials()
        with make_server("127.0.0.1",0,make_app(identities,store),handler_class=QuietHandler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            def call():
                start=time.perf_counter()
                conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                try:
                    conn.request("GET","/api/tasks",headers={"Host":"127.0.0.1:8765","Authorization":"Bearer "+tokens[Role.OPERATOR.value]})
                    r=conn.getresponse()
                    body=json.loads(r.read())
                    success=r.status==200 and body.get("tasks")==[{"resource_id":"DEMO-INCIDENT","kind":"incident","state":"new","actions":["report"],"history":[]}]
                    return {"ms":(time.perf_counter()-start)*1000,"status":r.status,"success":success}
                except (OSError,ValueError,http.client.HTTPException):
                    return {"ms":(time.perf_counter()-start)*1000,"status":0,"success":False}
                finally:
                    conn.close()
            try:
                # Two warm-up calls excluded from both measured tiers.
                assert all(call()["success"] for _ in range(2))
                tiers=[]
                for concurrency in (1,5):
                    start=time.perf_counter()
                    with ThreadPoolExecutor(max_workers=concurrency) as pool:
                        rows=list(pool.map(lambda _:call(),range(20)))
                    elapsed=time.perf_counter()-start
                    durations=sorted(r["ms"] for r in rows)
                    success=sum(r["success"] for r in rows)
                    tiers.append({"concurrency":concurrency,"n":len(rows),"business_contract_success":success,
                                  "http_errors":sum(r["status"]!=200 for r in rows),
                                  "p50_ms":round(durations[ceil(.5*len(rows))-1],3),
                                  "p95_ms":round(durations[ceil(.95*len(rows))-1],3),
                                  "throughput_requests_s":round(len(rows)/elapsed,3),
                                  "wall_seconds":round(elapsed,6)})
                return {"scope":"synthetic_local_business_api_not_llm","path":"/api/tasks","python":platform.python_version(),
                        "sqlite":__import__("sqlite3").sqlite_version,"server":"wsgiref single-thread",
                        "warmup_excluded":2,"tiers":tiers,"energy_kwh":None,"cost_eur":None,
                        "limitations":"20 requests per tier; indicative p95. No inference or external telemetry; no production capacity claim."}
            finally:
                server.shutdown()
                thread.join(timeout=5)


if __name__=="__main__":
    report=run()
    print(json.dumps(report,indent=2))
    if any(t["business_contract_success"]!=t["n"] for t in report["tiers"]):
        raise SystemExit(1)
