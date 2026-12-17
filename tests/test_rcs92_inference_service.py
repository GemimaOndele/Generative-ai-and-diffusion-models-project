"""Tests HTTP RCS-92 : aucune sortie réseau distante ni inférence réelle."""
import json
import io
from contextlib import redirect_stdout
import os
import socket
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from pathlib import Path
from unittest.mock import patch

from tools.rcs92_inference_service import (
    OllamaLocalClient,
    Runtime,
    build_server,
    local_base_url,
    _local_opener,
    load_runtime,
)


class FakeTrace:
    trace_id = "trace-test-001"
    call_count = 1


class FakeResult:
    status = "ok"
    reason = "validated"
    answer = "Réponse de test non fournie par un LLM."
    model = "model-test"
    version = "version-test"
    strategy = "mono_a"
    traces = [FakeTrace()]


class FakeOrchestrator:
    def __init__(self):
        self.last_case = None
        self.calls = 0

    def run_mono(self, case, label):
        self.last_case = case
        self.calls += 1
        return FakeResult()

    def run_v2(self, case):
        self.last_case = case
        self.calls += 1
        return FakeResult()


class TestRCS92Service(unittest.TestCase):
    def setUp(self):
        self.orchestrator = FakeOrchestrator()
        self.runtime = Runtime(
            self.orchestrator,
            {"model": "model-A", "version": "v1", "provider": "test", "digest": "sha256:" + "a" * 64},
            {"model": "model-B", "version": "v2", "provider": "test", "digest": "sha256:" + "b" * 64},
        )
        self.server = build_server(port=0, runtime_loader=lambda: self.runtime)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def request(self, path, payload=None, headers=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = Request(self.base + path, data=data, headers=headers or {})
        try:
            with urlopen(req, timeout=3) as response:
                return response.status, json.loads(response.read())
        except HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_health_and_readiness_require_real_readiness_probe(self):
        self.assertEqual(self.request("/healthz")[0], 200)
        status, body = self.request("/readyz")
        self.assertEqual(status, 200)
        self.assertEqual(body["models"][0]["model"], "model-A")
        self.runtime.readiness_check = lambda: False
        status, body = self.request("/readyz")
        self.assertEqual(status, 503)
        self.assertEqual(body["inference_mode"], "NO_GO")

    def test_generate_uses_server_fixture_and_returns_trace(self):
        status, body = self.request(
            "/v1/generate",
            {"case_id": "T01", "strategy": "mono_a"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        for key in ("model", "version", "latency_ms", "trace_id"):
            self.assertIn(key, body)
        self.assertEqual(body["trace_id"], "trace-test-001")
        self.assertEqual(self.orchestrator.last_case.case_id, "T01")
        self.assertIn("Pompe à perfusion", self.orchestrator.last_case.input)
        self.assertEqual(body["model_digest"], "sha256:" + "a" * 64)

    def test_http_orchestrator_tp09_integration_with_synthetic_clients(self):
        # Exercise the actual HTTP handler + actual orchestration + actual sink.
        # DemoClient only: no Ollama, no paid requests, no clinical quality claim.
        from src.orchestrator import DemoClient, Orchestrator
        from src.tp09_observability import JsonlTraceSink, load_events

        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / "tp09-events.jsonl"
            orchestrator = Orchestrator(
                DemoClient("model-A"), DemoClient("model-B"),
                trace_sink=JsonlTraceSink(journal, run_id="rcs92-tp09-offline"),
            )
            self.runtime.orchestrator = orchestrator
            responses = []
            for strategy in ("mono_a", "mono_b"):
                status, body = self.request(
                    "/v1/generate", {"case_id": "T01", "strategy": strategy},
                    {"Content-Type": "application/json"},
                )
                self.assertEqual(status, 200, body)
                responses.append(body)
            events = load_events(journal)
            self.assertEqual(len(events), 2)
            self.assertEqual([e["trace_id"] for e in events],
                             [r["trace_id"] for r in responses])
            self.assertEqual(len({e["request_id"] for e in events}), 2)
            for event in events:
                self.assertEqual(event["case_id"], "T01")
                self.assertEqual(event["call_count"], 1)
                self.assertNotEqual(event["trace_id"], event["request_id"])
                self.assertTrue({"prompt", "answer", "context", "prompt_hash",
                                 "output_hash"}.isdisjoint(event))
            self.assertEqual(orchestrator.telemetry_health(),
                             {"enabled": True, "attempted": 2, "failed": 0, "written": 2})

    def test_runtime_is_cached_and_can_force_a_fresh_readiness_check(self):
        calls = []
        runtime = Runtime(
            self.orchestrator,
            self.runtime.model_a,
            self.runtime.model_b,
            readiness_check=lambda: calls.append("check") or True,
            ready_cache_seconds=30,
        )
        self.assertTrue(runtime.is_ready())
        self.assertTrue(runtime.is_ready())
        self.assertEqual(len(calls), 1)
        self.assertTrue(runtime.is_ready(force=True))
        self.assertEqual(len(calls), 2)

    def test_local_opener_ignores_environment_proxy_configuration(self):
        with patch("tools.rcs92_inference_service.urllib.request.build_opener",
                   wraps=urllib.request.build_opener) as builder:
            _local_opener()
        proxy_handlers = [handler for handler in builder.call_args.args
                          if isinstance(handler, urllib.request.ProxyHandler)]
        self.assertEqual(len(proxy_handlers), 1)
        self.assertEqual(proxy_handlers[0].proxies, {})

    def test_model_digest_is_rechecked_after_generation(self):
        checks = iter((True, False))
        self.runtime.readiness_check = lambda: next(checks)
        status, body = self.request(
            "/v1/generate", {"case_id": "T01", "strategy": "mono_a"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 503)
        self.assertEqual(body["reason"], "model_identity_changed_during_generation")
        self.assertNotIn("answer", body)

    def test_ollama_response_model_and_token_count_are_verified(self):
        client = OllamaLocalClient("model-A", "http://127.0.0.1:11434")
        with patch("tools.rcs92_inference_service._http_json", return_value={
            "model": "other-model", "response": "ok", "done": True, "eval_count": 2,
        }) as request:
            response = client.generate("synthetic", timeout_s=1, max_output_tokens=500)
        self.assertEqual(response.status, "error")
        self.assertEqual(response.error_type, "IncompleteOrMismatchedLocalGeneration")
        self.assertEqual(request.call_args.args[2]["options"]["num_predict"], 64)

    def test_smoke_probe_runs_http_contract_and_stores_metadata_only(self):
        from scripts import tp08_smoke

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "smoke.json"
            with patch.object(sys, "argv", [
                "tp08_smoke", "--base-url", self.base, "--allow-live",
                "--strategy", "mono_a", "--out", str(output),
            ]):
                self.assertEqual(tp08_smoke.main(), 0)
            evidence_text = output.read_text(encoding="utf-8")
            evidence = json.loads(evidence_text)
            self.assertEqual(evidence["decision"], "A_TESTER")
            self.assertEqual(evidence["inference"]["status"], "PASS")
            self.assertEqual(evidence["inference"]["model_digest"], "sha256:" + "a" * 64)
            self.assertFalse(evidence["prompt_stored"])
            self.assertFalse(evidence["answer_stored"])
            self.assertNotIn(FakeResult.answer, evidence_text)
            self.assertNotIn("Pompe à perfusion", evidence_text)
            self.assertIn("cpu_logical_count", evidence["hardware"])

    def test_readiness_only_smoke_uses_separate_default_artifact(self):
        from scripts import tp08_smoke

        with tempfile.TemporaryDirectory() as directory:
            previous = os.getcwd()
            os.chdir(directory)
            try:
                with patch.object(sys, "argv", ["tp08_smoke", "--base-url", self.base]):
                    self.assertEqual(tp08_smoke.main(), 0)
                readiness = Path("outputs/smoke_readiness.json")
                live_evidence = Path("evidence/smoke.json")
                self.assertTrue(readiness.is_file())
                self.assertFalse(live_evidence.exists())
                self.assertEqual(
                    json.loads(readiness.read_text(encoding="utf-8"))["decision"],
                    "READY_ONLY_INFERENCE_NOT_ATTEMPTED",
                )
            finally:
                os.chdir(previous)

    def test_readiness_only_smoke_cannot_overwrite_live_evidence(self):
        from scripts import tp08_smoke

        with tempfile.TemporaryDirectory() as directory:
            previous = os.getcwd()
            os.chdir(directory)
            try:
                target = Path("evidence/smoke.json")
                target.parent.mkdir(parents=True)
                target.write_text('{"decision":"A_TESTER","inference":{"status":"PASS"}}\n',
                                  encoding="utf-8")
                with patch.object(sys, "argv", [
                    "tp08_smoke", "--base-url", self.base, "--out", str(target),
                ]), patch.object(tp08_smoke, "call") as mocked_call:
                    self.assertEqual(tp08_smoke.main(), 2)
                mocked_call.assert_not_called()
                self.assertEqual(
                    json.loads(target.read_text(encoding="utf-8"))["decision"],
                    "A_TESTER",
                )
            finally:
                os.chdir(previous)

    def test_ambiguous_http_framing_is_rejected_before_body_processing(self):
        port = self.server.server_address[1]
        cases = (
            (
                "Transfer-Encoding: chunked\r\nContent-Length: 0\r\n",
                "ambiguous_http_framing",
            ),
            (
                "Content-Length: 0\r\nContent-Length: 0\r\n",
                "ambiguous_http_framing",
            ),
        )
        for headers, reason in cases:
            with self.subTest(headers=headers):
                request = (
                    f"POST /v1/generate HTTP/1.1\r\n"
                    f"Host: 127.0.0.1:{port}\r\n"
                    "Content-Type: application/json\r\n"
                    f"{headers}\r\n"
                ).encode("ascii")
                with socket.create_connection(("127.0.0.1", port), timeout=3) as client:
                    client.sendall(request)
                    chunks = []
                    while True:
                        chunk = client.recv(4096)
                        if not chunk:
                            break
                        chunks.append(chunk)
                response = b"".join(chunks)
                self.assertIn(b"400 Bad Request", response)
                # The stdlib HTTP parser may reject duplicate Content-Length
                # before our handler can emit its JSON error body.
                if headers.startswith("Transfer-Encoding:"):
                    self.assertIn(reason.encode("ascii"), response)
        self.assertEqual(self.orchestrator.calls, 0)

    def test_truncated_http_body_is_rejected_without_orchestration(self):
        port = self.server.server_address[1]
        request = (
            f"POST /v1/generate HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{port}\r\n"
            "Content-Type: application/json\r\n"
            "Content-Length: 40\r\n"
            "Connection: close\r\n\r\n"
            '{"case_id":"T01"}'
        ).encode("ascii")
        with socket.create_connection(("127.0.0.1", port), timeout=3) as client:
            client.sendall(request)
            client.shutdown(socket.SHUT_WR)
            chunks = []
            while True:
                chunk = client.recv(4096)
                if not chunk:
                    break
                chunks.append(chunk)
        response = b"".join(chunks)
        self.assertIn(b"400 Bad Request", response)
        self.assertIn(b'"reason":"invalid_json"', response)
        self.assertEqual(self.orchestrator.calls, 0)

    def test_logs_only_fixed_route_and_method_labels(self):
        captured = io.StringIO()
        with redirect_stdout(captured):
            self.assertEqual(self.request("/healthz?private=synthetic-secret")[0], 200)
            self.assertEqual(self.request("/unknown/synthetic-secret")[0], 404)
            request = Request(self.base + "/unknown/synthetic-secret",
                              method="SYNTHETICSECRET")
            with self.assertRaises(HTTPError) as error:
                urlopen(request, timeout=3)
            self.assertEqual(error.exception.code, 501)
            error.exception.close()
        log = captured.getvalue()
        self.assertIn("GET /healthz", log)
        self.assertIn("GET unknown_route", log)
        self.assertIn("OTHER unknown_route", log)
        self.assertNotIn("synthetic-secret", log)
        self.assertNotIn("SYNTHETICSECRET", log)

    def test_duplicate_json_keys_are_rejected_before_runtime(self):
        request = Request(self.base + "/v1/generate",
                          data=b'{"case_id":"T10","case_id":"T01"}',
                          headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=3)
        self.assertEqual(error.exception.code, 400)
        self.assertEqual(json.loads(error.exception.read())["reason"], "invalid_json")
        self.assertEqual(self.orchestrator.calls, 0)

    def test_free_text_payload_is_rejected_before_runtime(self):
        status, _ = self.request(
            "/v1/generate",
            {"case_id": "T01", "task": "free task", "input": "free text"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(self.orchestrator.calls, 0)

    def test_unknown_fixture_is_rejected_before_runtime(self):
        status, body = self.request(
            "/v1/generate", {"case_id": "UNVERSIONED"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 404)
        self.assertEqual(body["reason"], "unknown_fixture_id")
        self.assertEqual(self.orchestrator.calls, 0)

    def test_sensitive_fixture_refused_before_runtime(self):
        status, body = self.request(
            "/v1/generate", {"case_id": "T10"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["reason"], "human_review_required")
        self.assertEqual(self.orchestrator.calls, 0)

    def test_unknown_fields_and_invalid_json_shape_rejected(self):
        status, _ = self.request(
            "/v1/generate",
            {"case_id": "T01", "patient_name": "forbidden"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        status, _ = self.request(
            "/v1/generate", ["T01"], {"Content-Type": "application/json"}
        )
        self.assertEqual(status, 400)

    def test_foreign_origin_and_host_are_rejected(self):
        status, body = self.request(
            "/healthz", headers={"Origin": "http://attacker.example"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["reason"], "loopback_origin_required")

        req = Request(self.base + "/healthz", headers={
            "Host": "127.0.0.1.attacker.example:" + str(self.server.server_address[1])
        })
        try:
            with urlopen(req, timeout=3):
                self.fail("foreign Host must be rejected")
        except HTTPError as exc:
            self.assertEqual(exc.code, 403)

    def test_runtime_unavailable_is_no_go_not_demo(self):
        server = build_server(port=0, runtime_loader=lambda: (_ for _ in ()).throw(RuntimeError()))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            req = Request(base + "/readyz")
            with urlopen(req, timeout=3) as response:
                self.fail("readiness must be blocked without local runtime")
        except HTTPError as exc:
            self.assertEqual(exc.code, 503)
            self.assertEqual(json.loads(exc.read())["inference_mode"], "NO_GO")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_runtime_is_local_only_and_caps_output_tokens(self):
        env = {
            "RCS92_LIVE_INFERENCE_ENABLED": "1",
            "RCS92_DATA_AUTHORIZED": "1",
            "RCS92_OLLAMA_URL": "http://127.0.0.1:11434",
            "RCS92_MODEL_A": "model-a:latest",
            "RCS92_MODEL_A_VERSION": "version-a",
            "RCS92_MODEL_A_DIGEST": "a" * 64,
            "RCS92_MODEL_A_LICENSE": "license-a",
            "RCS92_MODEL_A_RIGHTS_VERIFIED": "1",
            "RCS92_MODEL_B": "model-b:latest",
            "RCS92_MODEL_B_VERSION": "version-b",
            "RCS92_MODEL_B_DIGEST": "b" * 64,
            "RCS92_MODEL_B_LICENSE": "license-b",
            "RCS92_MODEL_B_RIGHTS_VERIFIED": "1",
            "TP04_ALLOW_PAID_CALLS": "0",
        }
        with patch.dict(os.environ, env, clear=True):
            runtime = load_runtime()
        self.assertFalse(runtime.orchestrator.policy.allow_paid_calls)
        self.assertEqual(runtime.orchestrator.policy.max_output_tokens_per_call, 64)
        self.assertEqual(runtime.model_a["provider"], "ollama-local")
        self.assertEqual(runtime.model_b["provider"], "ollama-local")
        self.assertIsNone(runtime.orchestrator.trace_sink)

    def test_runtime_wires_opt_in_tp09_sink_from_private_external_path(self):
        from src.tp09_observability import JsonlTraceSink

        env = {
            "RCS92_LIVE_INFERENCE_ENABLED": "1",
            "RCS92_DATA_AUTHORIZED": "1",
            "RCS92_OLLAMA_URL": "http://127.0.0.1:11434",
            "RCS92_MODEL_A": "model-a:latest",
            "RCS92_MODEL_A_VERSION": "version-a",
            "RCS92_MODEL_A_DIGEST": "a" * 64,
            "RCS92_MODEL_A_LICENSE": "license-a",
            "RCS92_MODEL_A_RIGHTS_VERIFIED": "1",
            "RCS92_MODEL_B": "model-b:latest",
            "RCS92_MODEL_B_VERSION": "version-b",
            "RCS92_MODEL_B_DIGEST": "b" * 64,
            "RCS92_MODEL_B_LICENSE": "license-b",
            "RCS92_MODEL_B_RIGHTS_VERIFIED": "1",
            "RCS92_TP09_TRACE_PATH": "",
        }
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / "tp09-events.jsonl"
            env["RCS92_TP09_TRACE_PATH"] = str(journal)
            with patch.dict(os.environ, env, clear=True):
                runtime = load_runtime()
            self.assertIsInstance(runtime.orchestrator.trace_sink, JsonlTraceSink)
            self.assertEqual(runtime.orchestrator.trace_sink.path, journal.absolute())

    def test_runtime_rejects_distinct_tags_with_identical_model_digests(self):
        env = {
            "RCS92_LIVE_INFERENCE_ENABLED": "1",
            "RCS92_DATA_AUTHORIZED": "1",
            "RCS92_OLLAMA_URL": "http://127.0.0.1:11434",
            "RCS92_MODEL_A": "model-a:alias",
            "RCS92_MODEL_A_VERSION": "version-a",
            "RCS92_MODEL_A_DIGEST": "a" * 64,
            "RCS92_MODEL_A_LICENSE": "license-a",
            "RCS92_MODEL_A_RIGHTS_VERIFIED": "1",
            "RCS92_MODEL_B": "model-b:alias",
            "RCS92_MODEL_B_VERSION": "version-b",
            "RCS92_MODEL_B_DIGEST": "a" * 64,
            "RCS92_MODEL_B_LICENSE": "license-b",
            "RCS92_MODEL_B_RIGHTS_VERIFIED": "1",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "models_must_have_distinct_digests"):
                load_runtime()

    def test_runtime_requires_explicit_model_rights_verification(self):
        env = {
            "RCS92_LIVE_INFERENCE_ENABLED": "1",
            "RCS92_DATA_AUTHORIZED": "1",
            "RCS92_OLLAMA_URL": "http://127.0.0.1:11434",
            "RCS92_MODEL_A": "model-a:latest",
            "RCS92_MODEL_A_VERSION": "version-a",
            "RCS92_MODEL_A_DIGEST": "a" * 64,
            "RCS92_MODEL_A_LICENSE": "license-a",
            "RCS92_MODEL_A_RIGHTS_VERIFIED": "0",
            "RCS92_MODEL_B": "model-b:latest",
            "RCS92_MODEL_B_VERSION": "version-b",
            "RCS92_MODEL_B_DIGEST": "b" * 64,
            "RCS92_MODEL_B_LICENSE": "license-b",
            "RCS92_MODEL_B_RIGHTS_VERIFIED": "1",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "model_usage_rights_not_verified"):
                load_runtime()

    def test_backend_url_must_be_strict_loopback(self):
        self.assertEqual(local_base_url("http://localhost:11434"), "http://127.0.0.1:11434")
        for url in (
            "https://127.0.0.1:11434",
            "http://127.0.0.1.attacker.example:11434",
            "http://user@127.0.0.1:11434",
            "http://127.0.0.1:11434/path",
            "http://127.0.0.1:11434/?next=remote",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    local_base_url(url)

    def test_ollama_client_does_not_follow_redirects(self):
        receiver_hits = []

        class ReceiverHandler(BaseHTTPRequestHandler):
            def do_POST(self):
                receiver_hits.append(self.path)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"response":"unexpected","done":true}')

            def log_message(self, *args):
                pass

        receiver = HTTPServer(("127.0.0.1", 0), ReceiverHandler)
        receiver_thread = threading.Thread(target=receiver.serve_forever, daemon=True)
        receiver_thread.start()

        class RedirectHandler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(307)
                self.send_header(
                    "Location",
                    f"http://127.0.0.1:{receiver.server_address[1]}/collect",
                )
                self.end_headers()

            def log_message(self, *args):
                pass

        redirect_server = HTTPServer(("127.0.0.1", 0), RedirectHandler)
        redirect_thread = threading.Thread(target=redirect_server.serve_forever, daemon=True)
        redirect_thread.start()
        try:
            client = OllamaLocalClient(
                "model-A", f"http://127.0.0.1:{redirect_server.server_address[1]}"
            )
            response = client.generate("synthetic prompt", timeout_s=1)
            self.assertEqual(response.status, "error")
            self.assertEqual(receiver_hits, [])
        finally:
            redirect_server.shutdown()
            redirect_server.server_close()
            redirect_thread.join(timeout=3)
            receiver.shutdown()
            receiver.server_close()
            receiver_thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
