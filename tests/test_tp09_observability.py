import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.tp09_observability import JsonlTraceSink, load_events
from src.orchestrator import CaseInput, DemoClient, Orchestrator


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

    def test_orchestrator_emits_trace_from_real_call_path(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path, run_id="run-integration")
            orchestrator = Orchestrator(DemoClient("model-a"), trace_sink=sink)
            result = orchestrator.run_mono(
                CaseInput(case_id="SYNTH-01", task="summarize", input="synthetic", category="usual")
            )
            self.assertEqual(result.status, "ok")
            events = load_events(path)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["trace_id"], result.traces[0].trace_id)
            self.assertEqual(events[0]["run_id"], "run-integration")

    def test_sink_failure_does_not_change_model_result(self):
        def broken_sink(_trace):
            raise OSError("disk unavailable")
        orchestrator = Orchestrator(DemoClient("model-a"), trace_sink=broken_sink)
        result = orchestrator.run_mono(
            CaseInput(case_id="SYNTH-02", task="summarize", input="synthetic", category="usual")
        )
        self.assertEqual(result.status, "ok")


if __name__ == "__main__":
    unittest.main()
