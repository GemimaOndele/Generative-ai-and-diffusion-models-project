"""TP08 smoke probe. Writes metadata only; never persists the prompt or answer."""
from __future__ import annotations
import argparse
import json
import os
import platform
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tp08_service import local_base_url, local_opener, SMOKE_CASE, SMOKE_PROMPT


def call(base: str, path: str, payload: dict | None = None, timeout: float = 65.0) -> tuple[int, dict, int]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        local_base_url(base) + path, data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    started = time.perf_counter()
    try:
        with local_opener().open(request, timeout=timeout) as response:
            status, body = response.status, response.read(100_000)
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read(100_000)
    except (OSError, urllib.error.URLError, TimeoutError):
        status, body = 0, b'{"error":"local_service_unavailable"}'
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        parsed = {}
    return status, parsed, elapsed_ms


def host_metadata() -> dict:
    """Return non-identifying hardware/runtime facts for reproducibility."""
    ram_total_mb = None
    try:
        page_size = os.sysconf("SC_PAGE_SIZE")
        page_count = os.sysconf("SC_PHYS_PAGES")
        if isinstance(page_size, int) and isinstance(page_count, int) and page_size > 0 and page_count > 0:
            ram_total_mb = round(page_size * page_count / (1024 * 1024))
    except (AttributeError, OSError, ValueError):
        pass
    return {
        "os": platform.system(),
        "architecture": platform.machine(),
        "cpu_logical_count": os.cpu_count(),
        "ram_total_mb": ram_total_mb,
        "python_version": platform.python_version(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("TP08_SERVICE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--allow-live", action="store_true", help="autorise un prompt synthétique vers le modèle local configuré")
    parser.add_argument("--out", default="evidence/smoke.json")
    args = parser.parse_args()
    try:
        args.base_url = local_base_url(args.base_url)
    except ValueError:
        print("Refus : le smoke test doit rester en loopback.", file=sys.stderr)
        return 2

    health_status, health, _ = call(args.base_url, "/healthz")
    ready_status, ready, _ = call(args.base_url, "/readyz")
    evidence = {
        "schema_version": "1.0",
        "service_url": args.base_url,
        "hardware": host_metadata(),
        "healthz": {"http_status": health_status, "status": health.get("status")},
        "readyz": {"http_status": ready_status, "ready": ready.get("ready"), "reason": ready.get("reason")},
        "inference": {"attempted": False, "status": "ND"},
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prompt_stored": False,
        "answer_stored": False,
    }
    if health_status != 200 or ready_status != 200 or ready.get("ready") is not True:
        evidence["decision"] = "NO_GO_TECHNIQUE"
    elif args.allow_live:
        # Fixed, non-sensitive synthetic test string; not included in evidence.
        status, result, elapsed = call(args.base_url, "/v1/generate", {
            "case_id": SMOKE_CASE,
            "category": "usual",
            "prompt": SMOKE_PROMPT,
        })
        answer = result.get("answer")
        success = (
            status == 200 and result.get("status") == "ok"
            and isinstance(answer, str) and bool(answer.strip())
            and bool(result.get("model")) and bool(result.get("version"))
            and isinstance(result.get("model_digest"), str)
            and result["model_digest"].startswith("sha256:")
            and len(result["model_digest"]) == 71
            and bool(result.get("trace_id")) and result.get("call_count") == 1
        )
        evidence["inference"] = {
            "attempted": True,
            "status": "PASS" if success else "FAIL",
            "http_status": status,
            "model": result.get("model"),
            "version": result.get("version"),
            "model_digest": result.get("model_digest"),
            "provider": result.get("provider"),
            "latency_ms": result.get("latency_ms", elapsed),
            "trace_id": result.get("trace_id"),
            "call_count": result.get("call_count"),
            "input_tokens": result.get("input_tokens"),
            "output_tokens": result.get("output_tokens"),
        }
        evidence["decision"] = "A_TESTER" if success else "NO_GO_TECHNIQUE"
    else:
        evidence["decision"] = "READY_ONLY_INFERENCE_NOT_ATTEMPTED"

    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"evidence_file": str(target), "decision": evidence["decision"], "inference": evidence["inference"]}, ensure_ascii=False))
    return 0 if evidence["decision"] != "NO_GO_TECHNIQUE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
