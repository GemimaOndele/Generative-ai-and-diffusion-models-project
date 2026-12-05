"""TP08 local inference adapter for RoboCare Sentinel (RCS-92).

This service is deliberately loopback-only and disabled unless explicit local
model and data-transfer settings are supplied. It talks only to a local Ollama
instance; it is not a production or medical-device service.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

MAX_BODY_BYTES = 16_384
MAX_PROMPT_CHARS = 8_000


@dataclass(frozen=True)
class Settings:
    model: str
    version: str
    backend_url: str
    enabled: bool
    data_authorized: bool

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            model=os.getenv("TP08_MODEL", "").strip(),
            version=os.getenv("TP08_MODEL_VERSION", "").strip(),
            backend_url=os.getenv("TP08_BACKEND_URL", "http://127.0.0.1:11434").rstrip("/"),
            enabled=os.getenv("TP08_ENABLE_INFERENCE", "0") == "1",
            data_authorized=os.getenv("TP08_DATA_AUTHORIZED", "0") == "1",
        )

    def validate(self) -> str | None:
        parsed = urlparse(self.backend_url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
                or parsed.username or parsed.password or parsed.path not in {"", "/"}
                or parsed.query or parsed.fragment):
            return "backend_must_be_loopback_http"
        if not parsed.port or not (1 <= parsed.port <= 65535):
            return "backend_port_required"
        if not self.model or not self.version:
            return "model_and_version_required"
        if not self.enabled:
            return "inference_disabled"
        if not self.data_authorized:
            return "data_transfer_not_authorized"
        return None


def _request_json(url: str, *, method: str = "GET", payload: dict[str, Any] | None = None, timeout: float = 5.0) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:  # nosec: URL is loopback-validated by Settings
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("backend_response_too_large")
    parsed = json.loads(raw.decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError("backend_response_invalid")
    return parsed


def readiness(settings: Settings) -> tuple[bool, str]:
    reason = settings.validate()
    if reason:
        return False, reason
    try:
        payload = _request_json(f"{settings.backend_url}/api/tags")
    except (OSError, URLError, TimeoutError, ValueError, json.JSONDecodeError):
        return False, "backend_unavailable_or_invalid"
    models = payload.get("models", [])
    available = {item.get("name") or item.get("model") for item in models if isinstance(item, dict)}
    if settings.model not in available:
        return False, "configured_model_not_loaded"
    return True, "ready"


def generate(settings: Settings, *, case_id: str, prompt: str, category: str = "usual") -> dict[str, Any]:
    trace_id = str(uuid.uuid4())
    reason = settings.validate()
    if reason:
        raise PermissionError(reason)
    if not isinstance(category, str):
        raise ValueError("invalid_category")
    if category.lower() in {"sensitive", "out_of_scope", "patient_data"}:
        raise PermissionError("category_requires_human_review")
    if not isinstance(case_id, str) or not case_id or len(case_id) > 80:
        raise ValueError("invalid_case_id")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_CHARS:
        raise ValueError("invalid_prompt")
    started = time.perf_counter()
    result = _request_json(
        f"{settings.backend_url}/api/generate",
        method="POST",
        payload={"model": settings.model, "prompt": prompt, "stream": False},
        timeout=60.0,
    )
    latency_ms = round((time.perf_counter() - started) * 1000)
    answer = result.get("response")
    actual_model = result.get("model")
    if not isinstance(answer, str) or not answer.strip() or actual_model != settings.model:
        raise ValueError("inference_result_missing_or_model_mismatch")
    return {
        "status": "ok",
        "case_id": case_id,
        "answer": answer,
        "model": actual_model,
        "version": settings.version,
        "provider": "ollama-local",
        "latency_ms": latency_ms,
        "trace_id": trace_id,
        "call_count": 1,
        "input_tokens": result.get("prompt_eval_count"),
        "output_tokens": result.get("eval_count"),
    }


def make_handler(settings: Settings):
    class Handler(BaseHTTPRequestHandler):
        server_version = "RoboCareTP08/0.1"

        def log_message(self, _format: str, *args: Any) -> None:
            # Never log request bodies, prompts, headers, or backend errors.
            return

        def _send(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._send(200, {"status": "ok", "service": "robocare-tp08"})
                return
            if self.path == "/readyz":
                ready, reason = readiness(settings)
                self._send(200 if ready else 503, {"ready": ready, "reason": reason})
                return
            self._send(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if self.path != "/v1/generate":
                self._send(404, {"error": "not_found"})
                return
            length = self.headers.get("Content-Length", "")
            if not length.isdigit() or int(length) > MAX_BODY_BYTES:
                self._send(413, {"error": "request_too_large_or_invalid"})
                return
            try:
                body = json.loads(self.rfile.read(int(length)).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("invalid_body")
                result = generate(
                    settings,
                    case_id=body.get("case_id", ""),
                    prompt=body.get("prompt", ""),
                    category=body.get("category", "usual"),
                )
                self._send(200, result)
            except PermissionError as exc:
                self._send(403, {"error": str(exc)})
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                self._send(400, {"error": "invalid_request"})
            except (OSError, URLError, TimeoutError):
                self._send(502, {"error": "local_model_backend_error"})

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("TP08 service must bind to loopback only")
    settings = Settings.from_env()
    server = ThreadingHTTPServer((host, port), make_handler(settings))
    print(f"RoboCare TP08 listening on http://{host}:{server.server_port} (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve(os.getenv("TP08_BIND_HOST", "127.0.0.1"), int(os.getenv("TP08_PORT", "8000")))
