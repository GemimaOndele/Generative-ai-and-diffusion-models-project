"""Bounded in-process observability for the synthetic local platform.

No payloads, identity, token, raw URL, or user-supplied trace identifier.
An availability alert opens after three consecutive readiness failures and
resolves on the next successful readiness probe. This is a demo SLO rule.
"""
from collections import Counter, deque
from datetime import datetime, timezone
from math import ceil, isfinite
from threading import RLock

PATHS = frozenset({"/api/me", "/api/tasks", "/api/advance", "/api/assign", "/api/quality",
                   "/healthz", "/readyz", "/api/dashboard", "/api/assistant/chat", "/api/assistant/search", "/api/assistant/feedback", "/api/profile/preferences", "/api/profile/photo", "/api/monitoring", "/api/auth/email/status"})
WINDOW = 100

def utc_now():
    return datetime.now(timezone.utc).isoformat()


class DemoTelemetry:
    def __init__(self):
        self._lock = RLock()
        self._rows = deque(maxlen=WINDOW)
        self._inference = deque(maxlen=WINDOW)
        self._alerts = deque(maxlen=20)
        self._failures = 0
        self._active = False

    def record(self, request_id, path, status, duration_ms, event_trace_id=None):
        if path not in PATHS:
            return
        with self._lock:
            row = {"request_id": request_id, "path": path, "status": int(status),
                   "duration_ms": round(max(0, duration_ms), 3), "utc": utc_now()}
            if event_trace_id:
                row["event_trace_id"] = event_trace_id
            self._rows.append(row)
            if path == "/readyz":
                if status >= 500:
                    self._failures += 1
                    if self._failures >= 3 and not self._active:
                        self._active = True
                        self._alerts.append({"state":"OPEN", "rule":"readiness_3_failures",
                                             "request_id":request_id, "utc":row["utc"]})
                elif status == 200:
                    self._failures = 0
                    if self._active:
                        self._active = False
                        self._alerts.append({"state":"RESOLVED", "rule":"readiness_3_failures",
                                             "request_id":request_id, "utc":row["utc"]})

    def record_assistant(self, result):
        status = result.get("llm_status")
        if status not in {"generated", "tool_result", "unavailable", "busy", "starting"}:
            return
        model = str(result.get("llm_model", "unavailable"))[:120]
        latency = result.get("llm_latency_ms")
        if type(latency) not in (int,float) or not isfinite(latency) or latency < 0:
            latency = None
        cpu = result.get("llm_cpu_ms")
        if type(cpu) not in (int,float) or not isfinite(cpu) or cpu < 0:
            cpu = None
        with self._lock:
            self._inference.append({"status":status,"model":model,"latency_ms":latency,"cpu_ms":cpu})

    def assistant_snapshot(self):
        with self._lock:
            rows = list(self._inference)
        measured = sorted(r["latency_ms"] for r in rows if r["status"]=="generated" and r["latency_ms"] is not None)
        cpu = sorted(r["cpu_ms"] for r in rows if r["status"]=="generated" and r["cpu_ms"] is not None)
        return {"n":len(rows),"statuses":dict(Counter(r["status"] for r in rows)),
                "models":dict(Counter(r["model"] for r in rows if r["status"]=="generated")),
                "measured_generations":len(measured),
                "p95_ms":measured[ceil(.95*len(measured))-1] if measured else None,
                "cpu_measured_generations":len(cpu),"cpu_total_ms":round(sum(cpu),1) if cpu else None,
                "cpu_p95_ms":cpu[ceil(.95*len(cpu))-1] if cpu else None,
                "energy_kwh":None,"scope":"observed_preview_responses_in_memory"}

    def snapshot(self):
        with self._lock:
            rows = list(self._rows)
            durations = sorted(r["duration_ms"] for r in rows)
            counts = Counter(str(r["status"]) for r in rows)
            return {"scope":"synthetic_local_api", "window_max_requests":WINDOW,
                    "n":len(rows), "statuses":dict(counts),
                    "p50_ms":durations[ceil(.5*len(durations))-1] if durations else None,
                    "p95_ms":durations[ceil(.95*len(durations))-1] if durations else None,
                    "p99_ms":durations[ceil(.99*len(durations))-1] if durations else None,
                    "server_errors":sum(r["status"] >= 500 for r in rows),
                    "readiness_alert_active":self._active, "alerts":list(self._alerts),
                    "recent_requests":rows[-20:], "assistant":self.assistant_snapshot(),
                    "limitations":"In-memory window, reset on restart; HTTP status and observed inference time are not business quality or energy consumption."}
