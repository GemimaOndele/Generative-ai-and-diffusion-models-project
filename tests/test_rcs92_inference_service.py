"""Tests HTTP RCS-92 : aucun appel fournisseur, aucune inférence simulée présentée live."""
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tools.rcs92_inference_service import Runtime, build_server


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
    def run_mono(self, case, label):
        return FakeResult()

    def run_v2(self, case):
        return FakeResult()


class TestRCS92Service(unittest.TestCase):
    def setUp(self):
        self.runtime = Runtime(
            FakeOrchestrator(),
            {"model": "model-A", "version": "v1", "provider": "test"},
            {"model": "model-B", "version": "v2", "provider": "test"},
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

    def test_health_and_readiness(self):
        self.assertEqual(self.request("/healthz")[0], 200)
        status, body = self.request("/readyz")
        self.assertEqual(status, 200)
        self.assertEqual(body["models"][0]["model"], "model-A")

    def test_generate_returns_trace_model_version_and_latency(self):
        status, body = self.request(
            "/v1/generate",
            {"case_id": "T01", "task": "résumer", "input": "texte fictif", "strategy": "mono_a"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        for key in ("model", "version", "latency_ms", "trace_id"):
            self.assertIn(key, body)
        self.assertEqual(body["trace_id"], "trace-test-001")

    def test_sensitive_case_refused_before_orchestrator(self):
        status, body = self.request(
            "/v1/generate",
            {"case_id": "T10", "task": "test", "input": "fictif", "category": "sensitive"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["reason"], "human_review_required")

    def test_unknown_fields_and_invalid_json_shape_rejected(self):
        status, _ = self.request(
            "/v1/generate",
            {"case_id": "T01", "task": "x", "input": "y", "patient_name": "forbidden"},
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)

    def test_runtime_unavailable_is_no_go_not_demo(self):
        server = build_server(port=0, runtime_loader=lambda: (_ for _ in ()).throw(RuntimeError()))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            req = Request(base + "/readyz")
            with urlopen(req, timeout=3) as response:
                self.fail("readiness must be blocked without live runtime")
        except HTTPError as exc:
            self.assertEqual(exc.code, 503)
            self.assertEqual(json.loads(exc.read())["inference_mode"], "NO_GO")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
