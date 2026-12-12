import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.tp09_observability import JsonlTraceSink, load_events


class TP09TraceSinkTests(unittest.TestCase):
    def make_trace(self):
        return SimpleNamespace(
            trace_id="trace-123", case_id="SYNTH-01", strategy="routing_a_b",
            model="model-a", model_version="v1", provider="local",
            latency_ms=125, call_count=1, status="ok", error_type=None,
            input_tokens=42, output_tokens=18, cost_eur=None, decision="routing_a_b",
            prompt_hash="abc123", output_hash="def456",
        )

    def test_writes_correlated_allowlisted_metadata_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "events.jsonl"
            JsonlTraceSink(path, run_id="run-test")(self.make_trace())
            event = load_events(path)[0]
            self.assertEqual(event["run_id"], "run-test")
            self.assertEqual(event["request_id"], "trace-123")
            self.assertEqual(event["trace_id"], "trace-123")
            self.assertEqual(event["latency_ms"], 125)
            self.assertIsNone(event["cost_eur"])
            self.assertNotIn("prompt", event)
            self.assertNotIn("answer", event)
            self.assertNotIn("text", event)
            self.assertTrue(event["timestamp_utc"].endswith("+00:00"))

    def test_appends_one_json_event_per_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path, run_id="run-test")
            sink(self.make_trace())
            sink(self.make_trace())
            self.assertEqual(len(load_events(path)), 2)

    def test_rejects_unknown_schema_version(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            path.write_text(json.dumps({"schema_version": "v0"}) + "\\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "schema_version"):
                load_events(path)


if __name__ == "__main__":
    unittest.main()
