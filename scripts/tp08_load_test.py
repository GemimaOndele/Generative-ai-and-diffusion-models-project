"""RCS-93 load probe. Only synthetic fixture T01; never stores prompts or answers."""
from __future__ import annotations
import argparse, concurrent.futures, csv, json, math, os, platform, statistics, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.rcs92_inference_service import local_base_url, _local_opener

CASE_ID = "T01"

def loopback_url(value):
    return local_base_url(value)

def request_json(base, path, payload=None, timeout=90.0):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type":"application/json"}, method="GET" if payload is None else "POST")
    start = time.perf_counter()
    try:
        with _local_opener().open(req, timeout=timeout) as response:
            status, body = response.status, response.read(100_000)
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read(100_000)
    except (OSError, urllib.error.URLError, TimeoutError):
        return 0, {}, round((time.perf_counter()-start)*1000, 3)
    elapsed = round((time.perf_counter()-start)*1000, 3)
    try: result = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError): result = {}
    return status, result if isinstance(result, dict) else {}, elapsed

def one_request(index, base, strategy, timeout):
    status, result, elapsed = request_json(base, "/v1/generate", {"case_id":CASE_ID,"strategy":strategy}, timeout)
    # Validate that the service emitted a trace, but deliberately discard its ID:
    # RCS-93 campaign exports retain aggregate metrics only (RCS-91 §10).
    ok = status == 200 and result.get("status") == "ok" and isinstance(result.get("trace_id"), str) and bool(result.get("trace_id"))
    return {"request_index":index,"http_status":status,"elapsed_ms":elapsed,"success":ok,"error_code":"" if ok else str(result.get("reason") or result.get("status") or "request_failed")[:80]}

def percentile(values, q):
    if not values: return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q*len(ordered))-1)]

def latency_summary(rows, successful=True):
    values = [row["elapsed_ms"] for row in rows if row["success"] is successful]
    return {
        "count": len(values),
        "min": min(values) if values else None,
        "mean": round(statistics.fmean(values), 3) if values else None,
        "p50": percentile(values, .50),
        "p95": percentile(values, .95),
        "max": max(values) if values else None,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("RCS92_SERVICE_URL","http://127.0.0.1:8080"))
    parser.add_argument("--requests", type=int, default=12)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--strategy", choices=("mono_a","mono_b","v2"), default="mono_a")
    parser.add_argument("--timeout", type=float, default=90.0)
    parser.add_argument("--out-prefix", default="")
    parser.add_argument("--allow-live", action="store_true", help="explicitly authorize local Ollama inference")
    args = parser.parse_args()
    if not args.allow_live:
        print("NO-GO: --allow-live required after RCS-91 and model-rights approval.", file=sys.stderr); return 2
    if not 1 <= args.requests <= 100 or not 1 <= args.concurrency <= 10 or not math.isfinite(args.timeout) or args.timeout <= 0:
        print("Invalid bounds: requests 1..100, concurrency 1..10, timeout positive.", file=sys.stderr); return 2
    try: base = loopback_url(args.base_url)
    except ValueError as exc: print(f"Refus: {exc}", file=sys.stderr); return 2
    hs, health, _ = request_json(base,"/healthz",timeout=5)
    rs, ready, _ = request_json(base,"/readyz",timeout=10)
    if hs != 200 or health.get("status") != "ok" or rs != 200 or ready.get("status") != "ready":
        print("NO-GO: health/readiness failed; no load requests sent.", file=sys.stderr); return 3
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        rows = list(pool.map(lambda i: one_request(i,base,args.strategy,args.timeout),range(1,args.requests+1)))
    wall = time.perf_counter()-started
    after_status, after_ready, _ = request_json(base,"/readyz",timeout=10)
    ok = sum(1 for r in rows if r["success"]); errors = len(rows)-ok
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = Path(args.out_prefix or f"outputs/rcs93_load_{stamp}_c{args.concurrency}_n{args.requests}")
    prefix.parent.mkdir(parents=True,exist_ok=True)
    summary = {
      "schema_version":"1.0","captured_at_utc":datetime.now(timezone.utc).isoformat(),
      "commit":os.getenv("RCS92_COMMIT_SHA") or os.getenv("GITHUB_SHA"),
      "service_url":base,"fixture_id":CASE_ID,"strategy":args.strategy,
      "requests":args.requests,"concurrency":args.concurrency,"successes":ok,"errors":errors,
      "error_rate":round(errors/args.requests,6),"wall_seconds":round(wall,3),
      "throughput_requests_per_second":round(args.requests/wall,4) if wall>0 else None,
      "latency_success_http_elapsed_ms":latency_summary(rows, True),
      "latency_failed_http_elapsed_ms":latency_summary(rows, False),
      "healthz_http_status":hs,"readyz_after_http_status":after_status,"readyz_after_status":after_ready.get("status"),
      "hardware":{"os":platform.system(),"architecture":platform.machine(),"cpu_logical_count":os.cpu_count(),"python_version":platform.python_version()},
      "prompt_stored":False,"answer_stored":False,
      "decision":"A_TESTER" if errors==0 and after_status==200 and after_ready.get("status")=="ready" else "NO_GO_TECHNIQUE"
    }
    json_path = Path(str(prefix) + ".json")
    csv_path = Path(str(prefix) + ".csv")
    with json_path.open("w",encoding="utf-8") as f:
        json.dump(summary,f,ensure_ascii=False,indent=2)
        f.write("\n")
    with csv_path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["request_index","http_status","elapsed_ms","success","error_code"])
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    print("CSV:",csv_path); print("JSON:",json_path)
    return 0 if summary["decision"]=="A_TESTER" else 4

if __name__ == "__main__":
    raise SystemExit(main())
