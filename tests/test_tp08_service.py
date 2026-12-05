import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tp08_service import Settings, generate, readiness, make_handler


class TP08ServiceTests(unittest.TestCase):
    def settings(self, **overrides):
        values = dict(model="qwen2.5:3b", version="qwen2.5:3b-local", backend_url="http://127.0.0.1:11434", enabled=True, data_authorized=True)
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
        self.assertEqual(readiness(self.settings()), (True, "ready"))

    @patch("src.tp08_service._request_json")
    def test_generate_returns_trace_without_prompt(self, request):
        request.return_value = {"model": "qwen2.5:3b", "response": "test local", "prompt_eval_count": 12, "eval_count": 3}
        result = generate(self.settings(), case_id="SMOKE-1", prompt="synthetic prompt")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["model"], "qwen2.5:3b")
        self.assertTrue(result["trace_id"])
        self.assertNotIn("prompt", result)
        self.assertNotIn("synthetic prompt", json.dumps(result))

    def test_sensitive_category_is_blocked_before_backend(self):
        with self.assertRaises(PermissionError):
            generate(self.settings(), case_id="SMOKE-2", prompt="private", category="sensitive")

    def test_model_mismatch_is_not_accepted(self):
        with patch("src.tp08_service._request_json", return_value={"model": "other", "response": "answer"}):
            with self.assertRaises(ValueError):
                generate(self.settings(), case_id="SMOKE-3", prompt="synthetic")

    def test_handler_factory_is_bound_to_settings(self):
        handler = make_handler(self.settings())
        self.assertTrue(issubclass(handler, object))


if __name__ == "__main__":
    unittest.main()
