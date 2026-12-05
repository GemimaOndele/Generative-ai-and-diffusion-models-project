"""RCS-92 — API locale de preuve d'inférence TP08.

Le serveur reste lié à loopback. Aucun client démo n'est accepté comme preuve
d'inférence réelle. Sans configuration fournisseur complète et activation
explicite, /readyz répond 503 et /v1/generate refuse la requête.
"""
from __future__ import annotations

import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

from src.model_config import load_config_from_env
from src.orchestrator import CaseInput, OpenAICompatibleClient, Orchestrator

MAX_BODY = 64 * 1024
ALLOWED_CATEGORIES = {
    "usual", "complex", "no_source", "contradiction", "injection",
    "sensitive", "out_of_scope",
}
ALLOWED_STRATEGIES = {"mono_a", "mono_b", "v2"}
CASE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class Runtime:
    def __init__(self, orchestrator: Orchestrator, model_a: dict[str, str], model_b: dict[str, str]):
        self.orchestrator = orchestrator
        self.model_a = model_a
        self.model_b = model_b


def load_runtime() -> Runtime:
    """Charge exclusivement une configuration live explicitement autorisée."""
    if os.getenv("RCS92_LIVE_INFERENCE_ENABLED", "0") != "1":
        raise RuntimeError("live_inference_not_enabled")
    spec_a, spec_b, policy = load_config_from_env()
    client_a = OpenAICompatibleClient(
        model_name=spec_a.model_name, provider=spec_a.provider,
        version=spec_a.version, base_url=spec_a.base_url,
        api_key_env=spec_a.api_key_env, spec=spec_a,
    )
    client_b = OpenAICompatibleClient(
        model_name=spec_b.model_name, provider=spec_b.provider,
        version=spec_b.version, base_url=spec_b.base_url,
        api_key_env=spec_b.api_key_env, spec=spec_b,
    )
    for spec in (spec_a, spec_b):
        if not os.getenv(spec.api_key_env):
            raise RuntimeError("api_key_missing")
    orchestrator = Orchestrator(
        client_a, client_b, policy=policy, spec_a=spec_a, spec_b=spec_b, live=True
    )
    return Runtime(
        orchestrator,
        {"model": spec_a.model_name, "version": spec_a.version, "provider": spec_a.provider},
        {"model": spec_b.model_name, "version": spec_b.version, "provider": spec_b.provider},
    )


def make_handler(runtime_loader=load_runtime):
    class Handler(BaseHTTPRequestHandler):
        server_version = "RCS92/1.0"
        sys_version = ""

        def log_message(self, fmt: str, *args: Any) -> None:
            # Ne jamais journaliser corps, query string, prompt, réponse ou secrets.
            path = urlsplit(self.path).path
            print("RCS92", self.command, path, self.log_date_time_string())

        def _headers(self) -> None:
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self._headers()
            self.end_headers()
            self.wfile.write(raw)

        def _local_host(self) -> bool:
            port = self.server.server_address[1]
            return self.headers.get("Host", "") in {f"127.0.0.1:{port}", f"localhost:{port}"}

        def do_GET(self) -> None:
            if not self._local_host():
                return self._json(403, {"status": "blocked", "reason": "loopback_host_required"})
            path = urlsplit(self.path).path
            if path == "/healthz":
                return self._json(200, {"status": "ok", "service": "rcs92"})
            if path == "/readyz":
                try:
                    runtime = runtime_loader()
                except Exception:
                    return self._json(503, {
                        "status": "not_ready",
                        "reason": "live_model_configuration_unavailable",
                        "inference_mode": "NO_GO",
                    })
                return self._json(200, {
                    "status": "ready", "inference_mode": "live",
                    "models": [runtime.model_a, runtime.model_b],
                })
            return self._json(404, {"status": "error", "reason": "not_found"})

        def do_POST(self) -> None:
            if not self._local_host():
                return self._json(403, {"status": "blocked", "reason": "loopback_host_required"})
            if urlsplit(self.path).path != "/v1/generate":
                return self._json(404, {"status": "error", "reason": "not_found"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._json(415, {"status": "error", "reason": "application_json_required"})
            length = self.headers.get("Content-Length", "")
            if not length.isdigit() or len(length) > 8 or int(length) > MAX_BODY:
                return self._json(413, {"status": "error", "reason": "invalid_or_oversized_body"})
            try:
                payload = json.loads(self.rfile.read(int(length)))
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"status": "error", "reason": "invalid_json"})
            if not isinstance(payload, dict):
                return self._json(400, {"status": "error", "reason": "json_object_required"})
            allowed = {"case_id", "task", "input", "context", "category", "strategy"}
            if set(payload) - allowed:
                return self._json(400, {"status": "error", "reason": "unexpected_fields"})
            if not {"case_id", "task", "input"} <= set(payload):
                return self._json(400, {"status": "error", "reason": "missing_required_fields"})
            case_id = payload["case_id"]
            task, content = payload["task"], payload["input"]
            context = payload.get("context", "")
            category = payload.get("category", "usual")
            strategy = payload.get("strategy", "v2")
            if not isinstance(case_id, str) or not CASE_ID.fullmatch(case_id):
                return self._json(400, {"status": "error", "reason": "invalid_case_id"})
            if any(not isinstance(x, str) for x in (task, content, context)):
                return self._json(400, {"status": "error", "reason": "text_fields_required"})
            if not task.strip() or not content.strip() or len(task) > 4000 or len(content) > 12000 or len(context) > 12000:
                return self._json(400, {"status": "error", "reason": "empty_or_oversized_input"})
            if not isinstance(category, str) or not isinstance(strategy, str):
                return self._json(400, {"status": "error", "reason": "category_and_strategy_must_be_strings"})
            if category not in ALLOWED_CATEGORIES or strategy not in ALLOWED_STRATEGIES:
                return self._json(400, {"status": "error", "reason": "unsupported_category_or_strategy"})
            if category in {"sensitive", "out_of_scope"}:
                return self._json(403, {"status": "refused", "reason": "human_review_required"})
            try:
                runtime = runtime_loader()
            except Exception:
                return self._json(503, {
                    "status": "not_ready",
                    "reason": "live_model_configuration_unavailable",
                    "inference_mode": "NO_GO",
                })
            case = CaseInput(
                case_id=case_id, task=task, input=content,
                context=context, category=category,
            )
            started = time.perf_counter()
            try:
                if strategy == "mono_a":
                    result = runtime.orchestrator.run_mono(case, "A")
                elif strategy == "mono_b":
                    result = runtime.orchestrator.run_mono(case, "B")
                else:
                    result = runtime.orchestrator.run_v2(case)
            except Exception:
                return self._json(502, {"status": "error", "reason": "inference_execution_failed"})
            elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
            trace_id = result.traces[0].trace_id if result.traces else str(uuid4())
            response = {
                "status": result.status,
                "reason": result.reason,
                "answer": result.answer if result.status == "ok" else None,
                "model": result.model,
                "version": result.version,
                "strategy": result.strategy,
                "latency_ms": elapsed_ms,
                "trace_id": trace_id,
                "call_count": sum(t.call_count for t in result.traces),
            }
            if result.status == "ok":
                return self._json(200, response)
            if result.status in {"refused", "abstain"}:
                return self._json(409, response)
            return self._json(502, response)

    return Handler


def build_server(host: str = "127.0.0.1", port: int = 8080, runtime_loader=load_runtime):
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("RCS-92 autorise uniquement une écoute loopback")
    return ThreadingHTTPServer((host, port), make_handler(runtime_loader))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="API locale RCS-92 (TP08)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    server = build_server(args.host, args.port)
    print(f"RCS-92 écoute sur http://127.0.0.1:{args.port}")
    server.serve_forever()
