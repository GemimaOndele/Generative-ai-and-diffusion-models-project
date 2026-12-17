import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.tp09_observability import JsonlTraceSink, load_events
from src.orchestrator import CaseInput, DemoClient, Orchestrator


class TP09TraceSinkTests(unittest.TestCase):
    def make_trace(self):
        return SimpleNamespace(
            trace_id="trace-123", request_id="request-456", case_id="T01", strategy="routing_a_b",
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
            self.assertEqual(event["request_id"], "request-456")
            self.assertEqual(event["trace_id"], "trace-123")
            self.assertEqual(event["latency_ms"], 125)
            self.assertIsNone(event["cost_eur"])
            self.assertNotIn("prompt", event)
            self.assertNotIn("answer", event)
            self.assertNotIn("text", event)
            self.assertNotIn("prompt_hash", event)
            self.assertNotIn("output_hash", event)
            self.assertTrue(event["timestamp_utc"].endswith("+00:00"))

    def test_appends_one_json_event_per_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path, run_id="run-test")
            sink(self.make_trace())
            second = self.make_trace()
            second.trace_id = "trace-124"
            sink(second)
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
                CaseInput(case_id="T01", task="summarize", input="synthetic", category="usual")
            )
            self.assertEqual(result.status, "ok")
            events = load_events(path)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["trace_id"], result.traces[0].trace_id)
            self.assertEqual(events[0]["run_id"], "run-integration")

    def test_cascade_correlates_two_calls_without_reusing_request_id(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            orchestrator = Orchestrator(DemoClient("model-a", behavior={"synthetic": "invalid"}),
                                        DemoClient("model-b"), trace_sink=JsonlTraceSink(path))
            case = CaseInput(case_id="T01", task="summarize", input="synthetic")
            with patch.dict("os.environ", {"ALLOW_B_DATA": "1", "TP04_BUDGET_EXCEEDED": "0"}):
                result = orchestrator.run_cascade(case)
                orchestrator.run_cascade(case)
            events = load_events(path)
            self.assertEqual(result.status, "ok")
            self.assertEqual(len(events), 4)
            self.assertEqual(events[0]["request_id"], events[1]["request_id"])
            self.assertEqual(events[2]["request_id"], events[3]["request_id"])
            self.assertNotEqual(events[0]["request_id"], events[2]["request_id"])
            self.assertEqual(len({event["trace_id"] for event in events}), 4)
            self.assertTrue(all(event["request_id"] != event["trace_id"] for event in events))
            from src.tp09_dashboard import build_dashboard
            self.assertEqual(build_dashboard(events)["request_count"], 2)

    def test_blocked_paths_are_journaled_without_model_call(self):
        for mode, category, budget, label, status, reason in (
            ("mono", "sensitive", "0", "A", "refused", "transfer_blocked"),
            ("cascade", "out_of_scope", "0", "A", "refused", "transfer_blocked"),
            ("routing", "sensitive", "0", "A", "refused", "transfer_blocked"),
            ("mono", "usual", "0", "B", "error", "model_not_configured"),
            ("mono", "usual", "1", "A", "abstain", "budget_exceeded"),
            ("cascade", "usual", "1", "A", "abstain", "budget_exceeded"),
            ("routing", "usual", "1", "A", "abstain", "budget_exceeded"),
        ):
            with self.subTest(mode=mode, reason=reason), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "events.jsonl"
                client = DemoClient("model-a")
                o = Orchestrator(client, trace_sink=JsonlTraceSink(path))
                case = CaseInput("T01", "summarize", "private synthetic fixture", category=category)
                with patch.object(client, "generate", side_effect=AssertionError("unexpected model call")), \
                     patch.dict("os.environ", {"TP04_BUDGET_EXCEEDED": budget}):
                    result = o.run_mono(case, label) if mode == "mono" else getattr(o, "run_" + mode)(case)
                self.assertEqual(result.status, status)
                events = load_events(path)
                self.assertEqual(len(events), 1)
                event = events[0]
                self.assertEqual((event["call_count"], event["status"], event["error_type"]), (0, status, reason))
                self.assertIsNone(event["input_tokens"])
                self.assertIsNone(event["output_tokens"])
                self.assertIsNone(event["cost_eur"])
                self.assertNotEqual(event["request_id"], event["trace_id"])
                self.assertNotIn("private synthetic fixture", path.read_text())
                self.assertEqual(o.telemetry_health()["written"], 1)

    def test_cascade_blocked_fallback_correlates_without_changing_benchmark_traces(self):
        from src.model_config import BenchmarkPolicy
        from src.tp09_dashboard import build_dashboard
        for reason, with_b, consent, cap in (
            ("model_b_missing", False, "1", 2),
            ("transfer_blocked", True, "0", 2),
            ("max_calls_per_case_reached", True, "1", 1),
        ):
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "events.jsonl"
                a = DemoClient("model-a", behavior={"synthetic": "invalid"})
                b = DemoClient("model-b")
                o = Orchestrator(a, b if with_b else None, policy=BenchmarkPolicy(max_calls_per_case=cap),
                                 trace_sink=JsonlTraceSink(path))
                with patch.object(b, "generate", side_effect=AssertionError("unexpected B call")), \
                     patch.dict("os.environ", {"ALLOW_B_DATA": consent, "TP04_BUDGET_EXCEEDED": "0"}):
                    result = o.run_cascade(CaseInput("T02", "summarize", "synthetic"))
                self.assertEqual(result.status, "abstain")
                self.assertEqual(len(result.traces), 1)
                first, second = load_events(path)
                self.assertEqual(first["request_id"], second["request_id"])
                self.assertNotEqual(first["trace_id"], second["trace_id"])
                self.assertEqual((first["call_count"], second["call_count"]), (1, 0))
                self.assertEqual(second["error_type"], reason)
                dashboard = build_dashboard([first, second])
                self.assertEqual(dashboard["request_count"], 1)
                self.assertEqual(dashboard["call_count"], 1)
                self.assertEqual(dashboard["blocked_before_call_count"], 1)
                self.assertEqual(dashboard["refused_count"], int(reason == "transfer_blocked"))

    def test_rejects_case_id_outside_versioned_workload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path)
            trace = self.make_trace()
            for value in ("T99", "PATIENT-01", "SYNTH-01", "private_name"):
                trace.case_id = value
                with self.assertRaisesRegex(ValueError, "case_id"):
                    sink(trace)
            self.assertFalse(path.exists())

    def test_sink_rejects_missing_or_reused_request_id(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path)
            trace = self.make_trace()
            for bad in (None, "", trace.trace_id):
                trace.request_id = bad
                with self.assertRaisesRegex(ValueError, "request_id"):
                    sink(trace)
            self.assertFalse(path.exists())

    def test_sink_failure_does_not_change_model_result(self):
        def broken_sink(_trace):
            raise OSError("disk unavailable")
        orchestrator = Orchestrator(DemoClient("model-a"), trace_sink=broken_sink)
        result = orchestrator.run_mono(
            CaseInput(case_id="T02", task="summarize", input="synthetic", category="usual")
        )
        self.assertEqual(result.status, "ok")
        self.assertEqual(orchestrator.telemetry_health(),
                         {"enabled": True, "attempted": 1, "failed": 1, "written": 0})

    def test_closed_schema_on_read_and_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path)
            sink(self.make_trace())
            event = load_events(path)[0]
            for key, value in (("unexpected", "private"), ("input_tokens", True),
                               ("output_tokens", -1), ("latency_ms", 0.5),
                               ("cost_eur", float("inf")), ("status", "invalid"),
                               ("call_count", 0), ("timestamp_utc", "2026-99-99+00:00")):
                with self.subTest(key=key):
                    path.write_text(json.dumps({**event, key: value}) + "\n", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_events(path)
            missing = dict(event)
            del missing["cost_eur"]
            path.write_text(json.dumps(missing) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_events(path)
            path.write_text(json.dumps(event)[:-1] + ', "run_id":"duplicate"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_events(path)
            path.unlink()
            trace = self.make_trace()
            trace.input_tokens = -1
            with self.assertRaises(ValueError):
                sink(trace)
            self.assertFalse(path.exists())

    def test_rotation_retains_only_bounded_complete_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path, run_id="run-test", max_bytes=700, backup_count=2)
            for i in range(5):
                trace = self.make_trace()
                trace.trace_id = f"trace-{i}"
                sink(trace)
            paths = [path, path.with_name("events.jsonl.1"), path.with_name("events.jsonl.2")]
            self.assertEqual(len(list(Path(directory).iterdir())), 3)
            self.assertTrue(all(p.stat().st_size <= 700 for p in paths))
            self.assertEqual([load_events(p)[0]["trace_id"] for p in paths],
                             ["trace-4", "trace-3", "trace-2"])

    def test_rejects_git_checkout_and_oversized_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo = root / "repo"
            repo.mkdir()
            (repo / ".git").mkdir()
            path = repo / "logs" / "events.jsonl"
            with self.assertRaisesRegex(ValueError, "Git"):
                JsonlTraceSink(path)(self.make_trace())
            self.assertFalse(path.parent.exists())
            path = root / "events.jsonl"
            with self.assertRaisesRegex(ValueError, "max_bytes"):
                JsonlTraceSink(path, max_bytes=1)(self.make_trace())
            self.assertFalse(path.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX permissions required")
    def test_private_modes_and_refuses_symlink_or_shared_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "private" / "events.jsonl"
            JsonlTraceSink(path)(self.make_trace())
            self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            path.chmod(0o644)
            with self.assertRaises(PermissionError):
                JsonlTraceSink(path)(self.make_trace())
            path.chmod(0o600)
            target = root / "target"
            target.write_text("unchanged", encoding="utf-8")
            alias = path.parent / "alias.jsonl"
            alias.symlink_to(target)
            with self.assertRaises(ValueError):
                JsonlTraceSink(alias)(self.make_trace())
            self.assertEqual(target.read_text(encoding="utf-8"), "unchanged")
            path.parent.chmod(0o755)
            with self.assertRaises(PermissionError):
                JsonlTraceSink(path)(self.make_trace())

    def test_health_counts_completed_callbacks(self):
        with tempfile.TemporaryDirectory() as directory:
            sink = JsonlTraceSink(Path(directory) / "events.jsonl")
            orchestrator = Orchestrator(DemoClient("model-a"), trace_sink=sink)
            self.assertEqual(orchestrator.telemetry_health()["attempted"], 0)
            orchestrator.run_mono(CaseInput("T01", "summarize", "synthetic"))
            self.assertEqual(orchestrator.telemetry_health(),
                             {"enabled": True, "attempted": 1, "failed": 0, "written": 1})
            self.assertFalse(Orchestrator(DemoClient("model-a")).telemetry_health()["enabled"])

    def test_threaded_writes_remain_valid_jsonl(self):
        from concurrent.futures import ThreadPoolExecutor

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            sink = JsonlTraceSink(path, run_id="run-threaded")

            def write_batch(worker_id):
                for index in range(20):
                    trace = self.make_trace()
                    trace.trace_id = f"trace-{worker_id}-{index}"
                    trace.request_id = f"request-{worker_id}-{index}"
                    sink(trace)

            with ThreadPoolExecutor(max_workers=8) as executor:
                list(executor.map(write_batch, range(8)))

            events = load_events(path)
            self.assertEqual(len(events), 160)
            self.assertEqual(len({event["trace_id"] for event in events}), 160)
            self.assertEqual(len({event["request_id"] for event in events}), 160)
            self.assertTrue(all(event["run_id"] == "run-threaded" for event in events))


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

    def test_dashboard_counts_abstentions_separately_from_errors(self):
        from src.tp09_dashboard import build_dashboard

        events = [
            {"schema_version": "tp09.llm_trace.v1", "status": "ok", "latency_ms": 100},
            {"schema_version": "tp09.llm_trace.v1", "status": "abstain", "latency_ms": None},
            {"schema_version": "tp09.llm_trace.v1", "status": "error", "latency_ms": None},
        ]
        report = build_dashboard(events)
        self.assertEqual(report["success_count"], 1)
        self.assertEqual(report["error_count"], 1)
        self.assertEqual(report["abstain_count"], 1)
        self.assertEqual(report["error_rate"], 0.333333)

    def test_dashboard_alerts_only_when_configured_threshold_is_exceeded(self):
        from src.tp09_dashboard import build_dashboard

        events = [
            {"schema_version": "tp09.llm_trace.v1", "status": "ok", "latency_ms": 250},
            {"schema_version": "tp09.llm_trace.v1", "status": "error", "latency_ms": 9999},
        ]
        report = build_dashboard(events, max_error_rate=0.25, max_p95_latency_ms=200)
        self.assertEqual([alert["type"] for alert in report["alerts"]], ["error_rate", "p95_latency_ms"])

    def test_unknown_tokens_are_not_zero_and_empty_cost_is_not_complete(self):
        from src.tp09_dashboard import build_dashboard
        event = {"schema_version": "tp09.llm_trace.v1", "status": "ok",
                 "input_tokens": None, "output_tokens": 0.5}
        report = build_dashboard([event])
        self.assertIsNone(report["tokens"]["input_sum_known"])
        self.assertIsNone(report["tokens"]["output_sum_known"])
        self.assertEqual(report["tokens"]["input_unknown_events"], 1)
        self.assertIsNone(report["cost_eur"]["sum_known"])
        self.assertFalse(build_dashboard([])["cost_eur"]["complete"])
        event["input_tokens"] = 0
        self.assertEqual(build_dashboard([event])["tokens"]["input_sum_known"], 0)

    def test_dashboard_does_not_infer_missing_model_calls(self):
        from src.tp09_dashboard import build_dashboard

        events = [
            {"schema_version": "tp09.llm_trace.v1", "status": "ok", "latency_ms": 100},
            {"schema_version": "tp09.llm_trace.v1", "status": "error", "call_count": 0},
            {"schema_version": "tp09.llm_trace.v1", "status": "ok", "call_count": 1},
        ]
        report = build_dashboard(events)
        self.assertEqual(report["call_count"], 1)
        self.assertEqual(report["blocked_before_call_count"], 1)

    def test_dashboard_rejects_invalid_thresholds_from_python_api(self):
        from src.tp09_dashboard import build_dashboard

        invalid_error_rates = (-0.01, 1.01, float("nan"), float("inf"), True)
        for threshold in invalid_error_rates:
            with self.subTest(max_error_rate=threshold):
                with self.assertRaisesRegex(ValueError, "max_error_rate"):
                    build_dashboard([], max_error_rate=threshold)

        invalid_latencies = (-1, float("nan"), float("inf"), True)
        for threshold in invalid_latencies:
            with self.subTest(max_p95_latency_ms=threshold):
                with self.assertRaisesRegex(ValueError, "max_p95_latency_ms"):
                    build_dashboard([], max_p95_latency_ms=threshold)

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
