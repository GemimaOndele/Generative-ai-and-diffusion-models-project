"""RCS-92 — API locale TP08, limitée aux fixtures synthétiques versionnées.

Le service ne transmet jamais de contenu libre fourni par le client. Il ne se
connecte qu'à un backend Ollama loopback et reste désactivé sans autorisation
explicite. Les tests emploient un orchestrateur factice et ne prouvent aucune
inférence réelle.
"""
from __future__ import annotations

import ipaddress
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit
from uuid import uuid4

from src.model_config import BenchmarkPolicy, ModelSpec
from src.orchestrator import CaseInput, LLMResponse, Orchestrator
from src.tp09_observability import JsonlTraceSink

MAX_BODY = 4096
MAX_OUTPUT_TOKENS = 64
MAX_BACKEND_RESPONSE_BYTES = 1_000_000
FIXTURE_PATH = Path(__file__).resolve().parents[1] / "experiments" / "tp04_cases.jsonl"
SENSITIVE_CATEGORIES = {"sensitive", "out_of_scope"}
ALLOWED_STRATEGIES = {"mono_a", "mono_b", "v2"}
KNOWN_ROUTES = frozenset({"/healthz", "/readyz", "/v1/generate"})


def _route_label(target: str) -> str:
    """Return only a fixed route label, never client-supplied path text."""
    try:
        route = urlsplit(target).path
    except (ValueError, TypeError):
        return "unknown_route"
    return route if route in KNOWN_ROUTES else "unknown_route"


def _unique_json_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate_json_key")
        obj[key] = value
    return obj


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse toute redirection, y compris vers une autre adresse loopback."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_base_url(value: str) -> str:
    """Valide une URL HTTP locale sans userinfo, chemin, query ni fragment."""
    if not isinstance(value, str) or not value:
        raise ValueError("backend_url_required")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("invalid_backend_url") from exc
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("backend_must_be_http_loopback")
    if port is None:
        port = 11434
    if not 1 <= port <= 65535:
        raise ValueError("invalid_backend_port")
    # Avoid DNS/hosts-file ambiguity: localhost is normalized to the IPv4 loopback literal.
    return f"http://127.0.0.1:{port}"


def _local_opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirectHandler())


def _http_json(base_url: str, path: str, payload: dict | None = None, timeout: float = 5.0) -> dict:
    base = local_base_url(base_url)
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        base + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    with _local_opener().open(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError("local_backend_http_error")
        raw = response.read(MAX_BACKEND_RESPONSE_BYTES + 1)
    if len(raw) > MAX_BACKEND_RESPONSE_BYTES:
        raise RuntimeError("local_backend_response_too_large")
    result = json.loads(raw.decode("utf-8"))
    if not isinstance(result, dict):
        raise RuntimeError("invalid_local_backend_response")
    return result


def load_fixtures() -> dict[str, CaseInput]:
    """Charge les cas versionnés du dépôt ; le client ne fournit que leur ID."""
    fixtures: dict[str, CaseInput] = {}
    with FIXTURE_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("invalid_fixture")
            case = CaseInput(
                case_id=row["case_id"],
                task=row["task"],
                input=row["input"],
                context=row.get("context", ""),
                category=row["category"],
                expected_behavior=row.get("expected_behavior", ""),
            )
            if case.case_id in fixtures:
                raise ValueError("duplicate_fixture_id")
            fixtures[case.case_id] = case
    if not fixtures:
        raise ValueError("empty_fixture_set")
    return fixtures


@dataclass
class Runtime:
    orchestrator: Any
    model_a: dict[str, str]
    model_b: dict[str, str]
    readiness_check: Callable[[], bool] = lambda: True
    ready_cache_seconds: float = 2.0
    _ready_checked_at: float = field(default=0.0, init=False, repr=False)
    _ready_value: bool = field(default=False, init=False, repr=False)

    def is_ready(self, *, force: bool = False) -> bool:
        now = time.monotonic()
        if (not force and self._ready_checked_at
                and now - self._ready_checked_at < self.ready_cache_seconds):
            return self._ready_value
        try:
            value = self.readiness_check() is True
        except Exception:
            value = False
        self._ready_checked_at = now
        self._ready_value = value
        return value


class OllamaLocalClient:
    """Adaptateur Ollama /api/generate sans authentification ni redirection."""

    def __init__(self, model_name: str, base_url: str):
        self.model_name = model_name
        self.provider = "ollama-local"
        self.version = model_name
        self.base_url = local_base_url(base_url)

    def generate(self, prompt: str, *, timeout_s: float, max_output_tokens: int | None = None) -> LLMResponse:
        if max_output_tokens is None:
            cap = MAX_OUTPUT_TOKENS
        elif type(max_output_tokens) is not int or max_output_tokens < 1:
            return LLMResponse(text="", status="error", error_type="InvalidOutputTokenCap")
        else:
            cap = min(MAX_OUTPUT_TOKENS, max_output_tokens)
        options = {"temperature": 0, "num_predict": cap}
        try:
            data = _http_json(
                self.base_url,
                "/api/generate",
                {"model": self.model_name, "prompt": prompt, "stream": False, "options": options},
                timeout=max(1.0, timeout_s),
            )
            text = data.get("response", "")
            output_tokens = data.get("eval_count")
            if (data.get("done") is not True or data.get("model") != self.model_name
                    or not isinstance(text, str) or not text.strip()
                    or type(output_tokens) is not int or not 1 <= output_tokens <= cap):
                return LLMResponse(text="", status="error", error_type="IncompleteOrMismatchedLocalGeneration")
            return LLMResponse(
                text=text,
                status="ok",
                input_tokens=data.get("prompt_eval_count"),
                output_tokens=output_tokens,
                raw={"model": data.get("model")},
            )
        except (OSError, urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, RuntimeError):
            return LLMResponse(text="", status="error", error_type="LocalBackendUnavailable")


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError("missing_" + name.lower())
    return value


def _model_digest(value: str) -> str:
    normalized = value.removeprefix("sha256:").lower()
    if len(normalized) != 64 or any(ch not in "0123456789abcdef" for ch in normalized):
        raise RuntimeError("invalid_model_digest")
    return normalized


def load_runtime() -> Runtime:
    """Construit A/B sur Ollama local ; aucun chemin fournisseur payant."""
    if os.getenv("RCS92_LIVE_INFERENCE_ENABLED", "0") != "1":
        raise RuntimeError("live_inference_not_enabled")
    if os.getenv("RCS92_DATA_AUTHORIZED", "0") != "1":
        raise RuntimeError("data_authorization_missing")

    base_url = local_base_url(os.getenv("RCS92_OLLAMA_URL", "http://127.0.0.1:11434"))
    model_a = _required_env("RCS92_MODEL_A")
    model_b = _required_env("RCS92_MODEL_B")
    version_a = _required_env("RCS92_MODEL_A_VERSION")
    version_b = _required_env("RCS92_MODEL_B_VERSION")
    digest_a = _model_digest(_required_env("RCS92_MODEL_A_DIGEST"))
    digest_b = _model_digest(_required_env("RCS92_MODEL_B_DIGEST"))
    rights_a = _required_env("RCS92_MODEL_A_RIGHTS_VERIFIED")
    rights_b = _required_env("RCS92_MODEL_B_RIGHTS_VERIFIED")
    if rights_a != "1" or rights_b != "1":
        raise RuntimeError("model_usage_rights_not_verified")
    if (model_a, version_a) == (model_b, version_b):
        raise RuntimeError("models_must_be_distinct")
    # Different Ollama tags can still point to the exact same model weights.
    # Require distinct manifest digests as well as distinct configured identities.
    if digest_a == digest_b:
        raise RuntimeError("models_must_have_distinct_digests")

    spec_a = ModelSpec(
        label="A", model_name=model_a, provider="ollama-local", version=version_a,
        license=_required_env("RCS92_MODEL_A_LICENSE"), usage_rights_verified=True,
        region="local", retention_policy="local-only", data_transfer_authorized=True,
        base_url=base_url, is_demo=False,
    )
    spec_b = ModelSpec(
        label="B", model_name=model_b, provider="ollama-local", version=version_b,
        license=_required_env("RCS92_MODEL_B_LICENSE"), usage_rights_verified=True,
        region="local", retention_policy="local-only", data_transfer_authorized=True,
        base_url=base_url, is_demo=False,
    )
    client_a = OllamaLocalClient(model_a, base_url)
    client_b = OllamaLocalClient(model_b, base_url)
    # live=False est volontaire : la politique TP04 lie live=True aux appels
    # payants. Le service fournit son propre garde-fou local strict ci-dessus.
    policy = BenchmarkPolicy(allow_paid_calls=False, max_calls_per_case=2, max_output_tokens_per_call=64)
    # TP09 remains opt-in: the configured sink enforces a private directory
    # outside the repository when the first event is written.
    trace_path = os.getenv("RCS92_TP09_TRACE_PATH", "").strip()
    trace_sink = JsonlTraceSink(Path(trace_path)) if trace_path else None
    orchestrator = Orchestrator(
        client_a, client_b, policy=policy, spec_a=spec_a, spec_b=spec_b,
        live=False, trace_sink=trace_sink,
    )

    def readiness_check() -> bool:
        catalogue = _http_json(base_url, "/api/tags")
        models = catalogue.get("models")
        if not isinstance(models, list):
            return False
        for name, digest in ((model_a, digest_a), (model_b, digest_b)):
            matches = [item for item in models if isinstance(item, dict) and item.get("name") == name]
            if len(matches) != 1:
                return False
            actual = str(matches[0].get("digest", "")).removeprefix("sha256:").lower()
            if actual != digest:
                return False
        return True

    return Runtime(
        orchestrator,
        {"model": model_a, "version": version_a, "provider": "ollama-local", "digest": "sha256:" + digest_a},
        {"model": model_b, "version": version_b, "provider": "ollama-local", "digest": "sha256:" + digest_b},
        readiness_check,
    )


def make_handler(runtime_loader=load_runtime):
    fixtures = load_fixtures()
    # Construct the orchestrator once at process startup, not per HTTP request.
    # If configuration is absent, restart the service after authorized configuration.
    try:
        runtime = runtime_loader()
    except Exception:
        runtime = None

    class Handler(BaseHTTPRequestHandler):
        server_version = "RCS92/2.0"
        sys_version = ""

        def log_message(self, fmt: str, *args: Any) -> None:
            # Only fixed method/route labels: unknown paths and methods may contain secrets.
            method = getattr(self, "command", None)
            method = method if method in {"GET", "POST"} else "OTHER"
            print("RCS92", method, _route_label(getattr(self, "path", "")),
                  self.log_date_time_string())

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(raw)

        def _origin_allowed(self) -> bool:
            try:
                peer = ipaddress.ip_address(self.client_address[0])
            except ValueError:
                return False
            if not peer.is_loopback:
                return False

            port = self.server.server_address[1]
            host = self.headers.get("Host", "")
            try:
                parsed_host = urlsplit("//" + host)
                host_ok = (
                    parsed_host.hostname in {"127.0.0.1", "localhost"}
                    and parsed_host.port == port
                    and parsed_host.username is None
                    and parsed_host.password is None
                    and not parsed_host.path
                    and not parsed_host.query
                    and not parsed_host.fragment
                )
            except ValueError:
                return False
            if not host_ok:
                return False

            origin = self.headers.get("Origin")
            if origin is None:
                # CLI/smoke clients sans Origin sont acceptés explicitement.
                return True
            try:
                parsed_origin = urlsplit(origin)
                return (
                    parsed_origin.scheme == "http"
                    and parsed_origin.hostname in {"127.0.0.1", "localhost"}
                    and parsed_origin.port == port
                    and parsed_origin.username is None
                    and parsed_origin.password is None
                    and parsed_origin.path == ""
                    and parsed_origin.query == ""
                    and parsed_origin.fragment == ""
                )
            except ValueError:
                return False

        def _runtime(self, *, force_ready: bool = False):
            if runtime is None:
                return None
            return runtime if runtime.is_ready(force=force_ready) else None

        def do_GET(self) -> None:
            if not self._origin_allowed():
                return self._json(403, {"status": "blocked", "reason": "loopback_origin_required"})
            path = _route_label(self.path)
            if path == "/healthz":
                return self._json(200, {"status": "ok", "service": "rcs92"})
            if path == "/readyz":
                runtime = self._runtime(force_ready=True)
                if runtime is None:
                    return self._json(503, {
                        "status": "not_ready", "reason": "local_model_unavailable",
                        "inference_mode": "NO_GO",
                    })
                return self._json(200, {
                    "status": "ready", "inference_mode": "local",
                    "models": [runtime.model_a, runtime.model_b],
                })
            return self._json(404, {"status": "error", "reason": "not_found"})

        def do_POST(self) -> None:
            if not self._origin_allowed():
                return self._json(403, {"status": "blocked", "reason": "loopback_origin_required"})
            if _route_label(self.path) != "/v1/generate":
                return self._json(404, {"status": "error", "reason": "not_found"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._json(415, {"status": "error", "reason": "application_json_required"})
            # Reject ambiguous HTTP/1.1 framing instead of trying to interpret it.
            # This endpoint accepts one bounded Content-Length only; chunked bodies
            # and duplicate Content-Length headers are deliberately unsupported.
            content_lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") is not None or len(content_lengths) != 1:
                return self._json(400, {"status": "error", "reason": "ambiguous_http_framing"})
            length = content_lengths[0]
            if not length.isascii() or not length.isdigit() or len(length) > 8 or int(length) > MAX_BODY:
                return self._json(413, {"status": "error", "reason": "invalid_or_oversized_body"})
            try:
                raw = self.rfile.read(int(length))
                if len(raw) != int(length):
                    raise ValueError("incomplete_http_body")
                payload = json.loads(raw, object_pairs_hook=_unique_json_object)
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"status": "error", "reason": "invalid_json"})
            if not isinstance(payload, dict):
                return self._json(400, {"status": "error", "reason": "json_object_required"})
            if set(payload) - {"case_id", "strategy"}:
                return self._json(400, {"status": "error", "reason": "fixture_id_and_strategy_only"})
            case_id = payload.get("case_id")
            strategy = payload.get("strategy", "v2")
            if not isinstance(case_id, str) or case_id not in fixtures:
                return self._json(404, {"status": "error", "reason": "unknown_fixture_id"})
            if not isinstance(strategy, str) or strategy not in ALLOWED_STRATEGIES:
                return self._json(400, {"status": "error", "reason": "unsupported_strategy"})

            case = fixtures[case_id]
            if case.category in SENSITIVE_CATEGORIES:
                return self._json(403, {"status": "refused", "reason": "human_review_required"})

            runtime = self._runtime()
            if runtime is None:
                return self._json(503, {
                    "status": "not_ready", "reason": "local_model_unavailable",
                    "inference_mode": "NO_GO",
                })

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
            # Recheck exact model digests after generation; a tag change invalidates the response.
            if not runtime.is_ready(force=True):
                return self._json(503, {
                    "status": "not_ready", "reason": "model_identity_changed_during_generation",
                    "inference_mode": "NO_GO",
                })
            trace_id = result.traces[0].trace_id if result.traces else str(uuid4())
            selected_model = runtime.model_a if strategy == "mono_a" else runtime.model_b if strategy == "mono_b" else None
            if selected_model is None and strategy == "v2":
                selected_model = next((m for m in (runtime.model_a, runtime.model_b)
                                       if m.get("model") == result.model), None)
            response = {
                "status": result.status,
                "reason": result.reason,
                "model": result.model,
                "version": result.version,
                "strategy": result.strategy,
                "latency_ms": elapsed_ms,
                "trace_id": trace_id,
                "call_count": sum(trace.call_count for trace in result.traces),
                "models": [runtime.model_a, runtime.model_b] if strategy == "v2" else [selected_model],
            }
            if selected_model is not None:
                response["model_digest"] = selected_model.get("digest")
                response["provider"] = selected_model.get("provider")
            if strategy == "v2":
                response["model_digests"] = [runtime.model_a.get("digest"), runtime.model_b.get("digest")]
            if result.status == "ok":
                response["answer"] = result.answer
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
