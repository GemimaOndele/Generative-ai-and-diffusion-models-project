"""Offline contract tests for the RCS-93 load probe."""
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from scripts import tp08_load_test as load


class LoadProbeTests(unittest.TestCase):
    def test_loopback_only(self):
        self.assertEqual(load.loopback_url("http://localhost:8080"), "http://127.0.0.1:8080")
        for value in ("https://127.0.0.1:8080", "http://example.com:8080", "http://127.0.0.1:8080/path", "http://127.0.0.1:8080?x=1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                load.loopback_url(value)

    def test_percentile_nearest_rank(self):
        self.assertEqual(load.percentile([10, 20, 30, 40], 0.50), 20)
        self.assertEqual(load.percentile([10, 20, 30, 40], 0.95), 40)
        self.assertIsNone(load.percentile([], 0.95))

    def test_one_request_does_not_return_answer_or_trace_id(self):
        fake = (200, {"status": "ok", "trace_id": "private-trace", "answer": "private answer"}, 12.5)
        with patch.object(load, "request_json", return_value=fake):
            row = load.one_request(1, "http://127.0.0.1:8080", "mono_a", 1.0)
        self.assertTrue(row["success"])
        self.assertNotIn("answer", row)
        self.assertNotIn("trace_id", row)
        self.assertEqual(set(row), {"request_index", "http_status", "elapsed_ms", "success", "error_code"})
        self.assertEqual(row["elapsed_ms"], 12.5)

    def test_failed_response_is_not_success(self):
        with patch.object(load, "request_json", return_value=(502, {"status": "error", "reason": "backend_error"}, 4.0)):
            row = load.one_request(1, "http://127.0.0.1:8080", "mono_a", 1.0)
        self.assertFalse(row["success"])
        self.assertEqual(row["error_code"], "backend_error")

    def test_failed_latencies_are_separated_from_success_percentiles(self):
        rows = [
            {"success": True, "elapsed_ms": 10.0},
            {"success": True, "elapsed_ms": 20.0},
            {"success": False, "elapsed_ms": 90000.0},
        ]
        successful = load.latency_summary(rows, True)
        failed = load.latency_summary(rows, False)
        self.assertEqual(successful["count"], 2)
        self.assertEqual(successful["max"], 20.0)
        self.assertEqual(successful["p95"], 20.0)
        self.assertEqual(failed["count"], 1)
        self.assertEqual(failed["max"], 90000.0)

    def test_non_finite_or_non_positive_timeout_exits_before_network(self):
        for value in ("nan", "inf", "-inf", "0"):
            with self.subTest(timeout=value):
                with patch.object(sys, "argv", ["tp08_load_test.py", "--allow-live", f"--timeout={value}"]):
                    with patch.object(load, "request_json") as request, redirect_stderr(io.StringIO()):
                        self.assertEqual(load.main(), 2)
                        request.assert_not_called()

    def test_direct_script_without_live_flag_exits_before_network(self):
        script = Path(load.__file__).resolve()
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run(
                [sys.executable, str(script), "--requests", "1"],
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=10,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--allow-live required", result.stderr)


if __name__ == "__main__":
    unittest.main()
