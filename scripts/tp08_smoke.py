"""RCS-92 smoke probe. Stores metadata only; never persists prompts or answers."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.rcs92_inference_service import local_base_url, _local_opener  # noqa: E402

SMOKE_CASE_ID = "T01"  # versioned synthetic fixture; never send free-form input


def call(base: str, path: str, payload: dict | None = None, timeout: float = 65.0) -> tuple[int, dict, int]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        local_base_url(base) + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    started = time.perf_counter()
    try:
        with _local_opener().open(request, timeout=timeout) as response:
            status, body = response.status, response.read(100_000)
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read(100_000)
    except (OSError, urllib.error.URLError, TimeoutError):
        status, body = 0, b'{"error":"local_service_unavailable"}'
    elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        parsed = {}
    return status, parsed, elapsed_ms


def host_metadata() -> dict:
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
    parser.add_argument("--base-url", default=os.getenv("RCS92_SERVICE_URL", "http://127.0.0.1:8080"))
    parser.add_argument("--allow-live", action="store_true", help="send only the versioned synthetic T01 fixture to local Ollama")
    parser.add_argument("--strategy", choices=("mono_a", "mono_b", "v2"), default="mono_a")
    parser.add_argument("--out", default=None, help="output path; readiness-only defaults to outputs/smoke_readiness.json, live evidence to evidence/smoke.json")
    args = parser.parse_args()
    target = Path(args.out) if args.out else Path(
        "evidence/smoke.json" if args.allow_live else "outputs/smoke_readiness.json"
    )
    canonical_live_evidence = (ROOT / "evidence" / "smoke.json").resolve()
    if not args.allow_live and (target == Path("evidence/smoke.json") or target.resolve() == canonical_live_evidence):
        print(
            "Refus : un smoke sans --allow-live ne peut pas écrire dans "
            "evidence/smoke.json, réservé à la preuve d'inférence réelle.",
            file=sys.stderr,
        )
        return 2

    try:
        args.base_url = local_base_url(args.base_url)
    except ValueError:
        print("Refus : le smoke test doit rester en loopback.", file=sys.stderr)
        return 2

    health_status, health, _ = call(args.base_url, "/healthz")
    ready_status, ready, _ = call(args.base_url, "/readyz")
    ready_models = ready.get("models") if isinstance(ready.get("models"), list) else []
    evidence = {
        "schema_version": "1.1",
        "service_url": args.base_url,
        "commit": os.getenv("RCS92_COMMIT_SHA") or os.getenv("GITHUB_SHA") or None,
        "hardware": host_metadata(),
        "healthz": {"http_status": health_status, "status": health.get("status")},
        "readyz": {
            "http_status": ready_status,
            "status": ready.get("status"),
            "model_count": len(ready_models),
            "models": [
                {key: model.get(key) for key in ("model", "version", "provider", "digest")}
                for model in ready_models if isinstance(model, dict)
            ],
        },
        "inference": {"attempted": False, "status": "ND"},
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prompt_stored": False,
        "answer_stored": False,
    }
    if health_status != 200 or ready_status != 200 or ready.get("status") != "ready":
        evidence["decision"] = "NO_GO_TECHNIQUE"
    elif args.allow_live:
        status, result, elapsed = call(
            args.base_url, "/v1/generate",
            {"case_id": SMOKE_CASE_ID, "strategy": args.strategy},
        )
        answer = result.get("answer")
        digest = result.get("model_digest")
        digests = result.get("model_digests")
        digest_ok = (
            isinstance(digest, str) and digest.startswith("sha256:") and len(digest) == 71
        ) or (
            isinstance(digests, list) and len(digests) == 2
            and all(isinstance(item, str) and item.startswith("sha256:") and len(item) == 71 for item in digests)
        )
        success = (
            status == 200 and result.get("status") == "ok"
            and isinstance(answer, str) and bool(answer.strip())
            and bool(result.get("model")) and bool(result.get("version"))
            and digest_ok and bool(result.get("trace_id"))
            and type(result.get("call_count")) is int and result["call_count"] >= 1
            and isinstance(result.get("latency_ms"), (int, float))
        )
        evidence["inference"] = {
            "attempted": True,
            "status": "PASS" if success else "FAIL",
            "http_status": status,
            "strategy": args.strategy,
            "model": result.get("model"),
            "version": result.get("version"),
            "provider": result.get("provider"),
            "model_digest": digest,
            "model_digests": digests,
            "latency_ms": result.get("latency_ms", elapsed),
            "http_elapsed_ms": elapsed,
            "trace_id": result.get("trace_id"),
            "call_count": result.get("call_count"),
            "input_tokens": result.get("input_tokens"),
            "output_tokens": result.get("output_tokens"),
        }
        evidence["decision"] = "A_TESTER" if success else "NO_GO_TECHNIQUE"
    else:
        evidence["decision"] = "READY_ONLY_INFERENCE_NOT_ATTEMPTED"

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "evidence_file": str(target),
        "decision": evidence["decision"],
        "inference": evidence["inference"],
    }, ensure_ascii=False))
    return 0 if evidence["decision"] != "NO_GO_TECHNIQUE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
