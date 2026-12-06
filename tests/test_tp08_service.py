import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tp08_service import (Settings, generate, readiness, make_handler,
                              local_base_url, local_opener, SMOKE_CASE, SMOKE_PROMPT, MAX_OUTPUT_TOKENS)


class TP08ServiceTests(unittest.TestCase):
    def settings(self, **overrides):
        values = dict(model="qwen2.5:3b", version="qwen2.5:3b-local", backend_url="http://127.0.0.1:11434", enabled=True, data_authorized=True, expected_digest="a"*64)
        values.update(overrides)
        return Settings(**values)

    def test_refuses_remote_backend(self):
        self.assertEqual(self.settings(backend_url="https://api.example.com").validate(), "backend_must_be_loopback_http")

    def test_refuses_when_not_authorized_or_disabled(self):
        self.assertEqual(self.settings(data_authorized=False).validate(), "data_transfer_not_authorized")
        self.assertEqual(self.settings(enabled=False).validate(), "inference_disabled")

    @patch("src.tp08_service._request_json")
    def test_readiness_requires_exact_model_loaded(self, request):
        request.return_value = {"models": [{"name": "other:latest"}]}
        self.assertEqual(readiness(self.settings()), (False, "configured_model_not_loaded"))
        request.return_value = {"models": [{"name": "qwen2.5:3b"}]}
        self.assertEqual(readiness(self.settings()), (False, "model_digest_missing_or_invalid"))
        request.return_value = {"models": [{"name": "qwen2.5:3b", "digest": "b"*64}]}
        self.assertEqual(readiness(self.settings()), (False, "model_digest_mismatch"))
        request.return_value = {"models": [{"name": "qwen2.5:3b", "digest": "sha256:"+"a"*64}]}
        self.assertEqual(readiness(self.settings()), (True, "ready"))

    @patch("src.tp08_service._request_json")
    def test_generate_returns_trace_without_prompt(self, request):
        catalogue = {"models": [{"name": "qwen2.5:3b", "digest": "a"*64}]}
        request.side_effect = [catalogue, {"model": "qwen2.5:3b", "response": "test local", "prompt_eval_count": 12, "eval_count": 3, "done": True}, catalogue]
        result = generate(self.settings(), case_id=SMOKE_CASE, prompt=SMOKE_PROMPT)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["model"], "qwen2.5:3b")
        self.assertTrue(result["trace_id"])
        self.assertNotIn("prompt", result)
        self.assertNotIn(SMOKE_PROMPT, json.dumps(result))
        self.assertEqual(request.call_args_list[1].kwargs["payload"]["options"]["num_predict"], MAX_OUTPUT_TOKENS)
        self.assertEqual(result["model_digest"], "sha256:"+"a"*64)
        self.assertEqual(request.call_count, 3)

    def test_sensitive_category_is_blocked_before_backend(self):
        with self.assertRaises(PermissionError):
            generate(self.settings(), case_id="SMOKE-2", prompt="private", category="sensitive")

    def test_model_mismatch_is_not_accepted(self):
        catalogue = {"models": [{"name": "qwen2.5:3b", "digest": "a"*64}]}
        with patch("src.tp08_service._request_json", side_effect=[catalogue, {"model": "other", "response": "answer"}]):
            with self.assertRaises(ValueError):
                generate(self.settings(), case_id=SMOKE_CASE, prompt=SMOKE_PROMPT)

    def test_expected_digest_required(self):
        for digest in ("", "latest", "a"*63, "g"*64):
            with self.subTest(digest=digest):
                self.assertEqual(self.settings(expected_digest=digest).validate(), "expected_model_digest_required")

    @patch("src.tp08_service._request_json")
    def test_mismatch_refuses_before_generation(self, request):
        request.return_value = {"models": [{"name": "qwen2.5:3b", "digest": "b"*64}]}
        with self.assertRaises(PermissionError):
            generate(self.settings(), case_id=SMOKE_CASE, prompt=SMOKE_PROMPT)
        self.assertEqual(request.call_count, 1)

    @patch("src.tp08_service._request_json")
    def test_incomplete_or_overbudget_response_refused(self, request):
        catalogue = {"models": [{"name": "qwen2.5:3b", "digest": "a"*64}]}
        for done, count in ((False, 1), (True, 0), (True, 65), (True, True), (True, None)):
            with self.subTest(done=done,count=count):
                request.side_effect = [catalogue, {"model": "qwen2.5:3b", "response": "answer", "done": done, "eval_count": count}]
                with self.assertRaises(ValueError):
                    generate(self.settings(), case_id=SMOKE_CASE, prompt=SMOKE_PROMPT)

    @patch("src.tp08_service._request_json")
    def test_digest_change_after_generation_refused(self, request):
        request.side_effect = [{"models": [{"name": "qwen2.5:3b", "digest": "a"*64}]}, {"model": "qwen2.5:3b", "response": "answer", "done": True, "eval_count": 1}, {"models": [{"name": "qwen2.5:3b", "digest": "b"*64}]}]
        with self.assertRaises(PermissionError):
            generate(self.settings(), case_id=SMOKE_CASE, prompt=SMOKE_PROMPT)

    def test_handler_factory_is_bound_to_settings(self):
        handler = make_handler(self.settings())
        self.assertTrue(issubclass(handler, object))


    def test_exact_origin_and_no_userinfo(self):
        for url in ("http://localhost.evil.invalid:8000", "http://127.0.0.1.evil.invalid:80",
                    "http://localhost:80@evil.invalid:80", "http://localhost:99999",
                    "http://localhost:80/path", "http://localhost:80?x=1",
                    "http://localhost:bad", "http://localhost:80#x"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                local_base_url(url)
        self.assertEqual(local_base_url("http://localhost:8000/"), "http://127.0.0.1:8000")

    @patch("src.tp08_service._request_json")
    def test_untrusted_category_and_prompt_fail_closed(self, request):
        for category, prompt in (("USUAL", SMOKE_PROMPT), ("usual", "arbitrary prompt"),
                                 ("unknown", SMOKE_PROMPT)):
            with self.assertRaises(PermissionError):
                generate(self.settings(), case_id=SMOKE_CASE, prompt=prompt, category=category)
        request.assert_not_called()

    @patch("src.tp08_service._request_json")
    def test_malformed_model_catalogue_not_ready(self, request):
        request.return_value = {"models": None}
        self.assertFalse(readiness(self.settings())[0])
        request.return_value = {"models": [{"name": ["not a string"]}]}
        self.assertFalse(readiness(self.settings())[0])

    def test_no_redirect_or_proxy(self):
        from urllib.request import ProxyHandler
        from urllib.error import URLError
        from src.tp08_service import NoRedirect
        from unittest.mock import Mock
        with self.assertRaises(URLError):
            NoRedirect().redirect_request(Mock(), None, 302, "", {}, "http://external.invalid")
        handlers = local_opener().handlers
        self.assertTrue(any(isinstance(h, NoRedirect) for h in handlers))
        self.assertFalse(any(isinstance(h, ProxyHandler) and h.proxies for h in handlers))

    def test_real_http_disabled_smoke_records_no_go(self):
        import tempfile
        import threading
        import urllib.request
        import urllib.error
        from http.server import ThreadingHTTPServer
        from scripts import tp08_smoke
        settings = self.settings(enabled=False)
        with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(settings)) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                with tempfile.TemporaryDirectory() as directory:
                    out = Path(directory) / "smoke.json"
                    with patch.object(sys, "argv", ["tp08_smoke", "--base-url", base, "--allow-live", "--out", str(out)]):
                        self.assertEqual(tp08_smoke.main(), 1)
                    result = json.loads(out.read_text())
                    self.assertEqual(result["healthz"]["http_status"], 200)
                    self.assertEqual(result["readyz"]["http_status"], 503)
                    self.assertFalse(result["inference"]["attempted"])
                    self.assertEqual(result["decision"], "NO_GO_TECHNIQUE")
                    self.assertNotIn(SMOKE_PROMPT, out.read_text())
                request = urllib.request.Request(base + "/healthz", headers={"Host": "external.invalid"})
                with self.assertRaises(urllib.error.HTTPError) as err:
                    local_opener().open(request, timeout=5)
                self.assertEqual(err.exception.code, 403)
                request = urllib.request.Request(base + "/healthz", headers={"Origin": "https://external.invalid"})
                with self.assertRaises(urllib.error.HTTPError) as err:
                    local_opener().open(request, timeout=5)
                self.assertEqual(err.exception.code, 403)
            finally:
                server.shutdown()
                worker.join(timeout=5)

    def test_real_http_redirect_is_refused(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from urllib.error import URLError
        from urllib.request import Request

        state = {"redirect_target_hit": False}

        class RedirectHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/redirect":
                    self.send_response(307)
                    self.send_header("Location", "/capture")
                    self.end_headers()
                elif self.path == "/capture":
                    state["redirect_target_hit"] = True
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"models": []}')
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, _format, *args):
                return

        with ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                request = Request(f"http://127.0.0.1:{server.server_port}/redirect")
                with self.assertRaises(URLError):
                    local_opener().open(request, timeout=3)
                self.assertFalse(state["redirect_target_hit"])
            finally:
                server.shutdown()
                worker.join(timeout=3)

    def test_real_http_rejects_undeclared_request_fields(self):
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer

        settings = self.settings(enabled=False)
        with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(settings)) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                request = urllib.request.Request(
                    f"http://127.0.0.1:{server.server_port}/v1/generate",
                    data=json.dumps({
                        "case_id": SMOKE_CASE,
                        "prompt": SMOKE_PROMPT,
                        "category": "usual",
                        "patient_name": "must-not-be-accepted",
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with patch("src.tp08_service.generate") as generate_mock:
                    with self.assertRaises(urllib.error.HTTPError) as error:
                        urllib.request.urlopen(request, timeout=3)
                    self.assertEqual(error.exception.code, 400)
                    self.assertEqual(json.loads(error.exception.read()), {"error": "unexpected_fields"})
                    generate_mock.assert_not_called()
            finally:
                server.shutdown()
                worker.join(timeout=3)


    def test_real_http_live_smoke_contract_with_local_backend_stub(self):
        import tempfile
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from scripts import tp08_smoke

        digest = "a" * 64
        state = {"generate_calls": 0, "payload": None}

        class OllamaStub(BaseHTTPRequestHandler):
            def _send(self, payload):
                raw = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                if self.path != "/api/tags":
                    self.send_error(404)
                    return
                self._send({"models": [{"name": "qwen2.5:3b", "digest": digest}]})

            def do_POST(self):
                state["generate_calls"] += 1
                state["payload"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self._send({
                    "model": "qwen2.5:3b",
                    "response": "synthetic fixture response",
                    "done": True,
                    "prompt_eval_count": 9,
                    "eval_count": 5,
                })

            def log_message(self, _format, *args):
                return

        with ThreadingHTTPServer(("127.0.0.1", 0), OllamaStub) as backend:
            backend_worker = threading.Thread(target=backend.serve_forever, daemon=True)
            backend_worker.start()
            settings = self.settings(backend_url=f"http://127.0.0.1:{backend.server_port}")
            with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(settings)) as service:
                service_worker = threading.Thread(target=service.serve_forever, daemon=True)
                service_worker.start()
                try:
                    with tempfile.TemporaryDirectory() as directory:
                        out = Path(directory) / "smoke.json"
                        with patch.object(sys, "argv", [
                            "tp08_smoke", "--base-url", f"http://127.0.0.1:{service.server_port}",
                            "--allow-live", "--out", str(out),
                        ]):
                            self.assertEqual(tp08_smoke.main(), 0)
                        evidence_text = out.read_text(encoding="utf-8")
                        evidence = json.loads(evidence_text)
                        self.assertEqual(evidence["decision"], "A_TESTER")
                        self.assertEqual(evidence["inference"]["status"], "PASS")
                        self.assertEqual(evidence["inference"]["model"], "qwen2.5:3b")
                        self.assertEqual(evidence["inference"]["model_digest"], "sha256:" + digest)
                        self.assertTrue(evidence["inference"]["trace_id"])
                        self.assertEqual(evidence["inference"]["call_count"], 1)
                        self.assertFalse(evidence["prompt_stored"])
                        self.assertFalse(evidence["answer_stored"])
                        self.assertNotIn(SMOKE_PROMPT, evidence_text)
                        self.assertNotIn("synthetic fixture response", evidence_text)
                        self.assertIn("cpu_logical_count", evidence["hardware"])
                        self.assertIn("ram_total_mb", evidence["hardware"])
                    self.assertEqual(state["generate_calls"], 1)
                    self.assertEqual(state["payload"]["prompt"], SMOKE_PROMPT)
                    self.assertEqual(state["payload"]["options"]["num_predict"], MAX_OUTPUT_TOKENS)
                finally:
                    service.shutdown()
                    service_worker.join(timeout=3)
            backend.shutdown()
            backend_worker.join(timeout=3)

if __name__ == "__main__":
    unittest.main()
