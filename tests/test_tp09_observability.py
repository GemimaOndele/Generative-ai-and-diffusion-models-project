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
            path.write_text(json.dumps({"schema_version": "v0"}) + "\n", encoding="utf-8")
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



class TP09DashboardTests(unittest.TestCase):
    def test_dashboard_aggregates_success_metrics_and_keeps_unknown_costs(self):
        from src.tp09_dashboard import build_dashboard

        events = [
            {"schema_version": "tp09.llm_trace.v1", "run_id": "r1", "status": "ok",
             "latency_ms": 100, "input_tokens": 10, "output_tokens": 5, "cost_eur": None,
             "decision": "mono_a"},
            {"schema_version": "tp09.llm_trace.v1", "run_id": "r1", "status": "error",
             "latency_ms": 9000, "input_tokens": None, "output_tokens": None, "cost_eur": 0.02,
             "decision": "fallback"},
            {"schema_version": "tp09.llm_trace.v1", "run_id": "r2", "status": "ok",
             "latency_ms": 300, "input_tokens": 20, "output_tokens": 8, "cost_eur": 0.01,
             "decision": "mono_b"},
        ]
        report = build_dashboard(events)
        self.assertEqual(report["event_count"], 3)
        self.assertEqual(report["success_count"], 2)
        self.assertEqual(report["error_count"], 1)
        self.assertEqual(report["latency_success_ms"]["p50"], 100)
        self.assertEqual(report["latency_success_ms"]["p95"], 300)
        self.assertEqual(report["tokens"]["input_sum_known"], 30)
        self.assertEqual(report["cost_eur"]["sum_known"], 0.03)
        self.assertFalse(report["cost_eur"]["complete"])
        self.assertEqual(report["cost_eur"]["unknown_events"], 1)
        self.assertEqual(report["fallback_count"], 1)
        self.assertEqual(report["run_count"], 2)

    def test_dashboard_alerts_only_when_configured_threshold_is_exceeded(self):
        from src.tp09_dashboard import build_dashboard

        events = [
            {"schema_version": "tp09.llm_trace.v1", "status": "ok", "latency_ms": 250},
            {"schema_version": "tp09.llm_trace.v1", "status": "error", "latency_ms": 9999},
        ]
        report = build_dashboard(events, max_error_rate=0.25, max_p95_latency_ms=200)
        self.assertEqual([alert["type"] for alert in report["alerts"]], ["error_rate", "p95_latency_ms"])

    def test_dashboard_rejects_unknown_schema(self):
        from src.tp09_dashboard import build_dashboard
        with self.assertRaisesRegex(ValueError, "schema_version"):
            build_dashboard([{"schema_version": "tp09.v0"}])

    def test_rejects_non_object_jsonl_event(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            path.write_text('[]\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non objet"):
                load_events(path)


if __name__ == "__main__":
    unittest.main()
