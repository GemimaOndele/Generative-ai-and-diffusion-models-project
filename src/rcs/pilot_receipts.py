"""Compute machine-to-team latency from a read-only, authorized gateway export."""
from datetime import datetime
import json
from math import ceil
from pathlib import Path
from statistics import median


def utc(value):
    if not isinstance(value, str) or len(value) > 40 or not value.endswith("Z"):
        raise ValueError("a UTC timestamp is required")
    return datetime.fromisoformat(value)


def receipt_metrics(path):
    with Path(path).open("rb") as file:
        raw = file.read(750_001)
    if len(raw) > 750_000:
        raise ValueError("export too large")
    payload = json.loads(raw)
    if (not isinstance(payload, dict) or set(payload) != {"schema", "synchronized_clocks", "events"}
            or payload["schema"] != "rcs-alert-receipts-v1" or payload["synchronized_clocks"] is not True
            or not isinstance(payload["events"], list) or len(payload["events"]) > 3000):
        raise ValueError("invalid receipt export")
    seen = set()
    durations = []
    for event in payload["events"]:
        if not isinstance(event, dict) or set(event) != {"event_id", "machine_utc", "team_received_utc"}:
            raise ValueError("invalid receipt")
        ident = event["event_id"]
        if not isinstance(ident, str) or not 1 <= len(ident) <= 64 or ident in seen:
            raise ValueError("duplicate or invalid event")
        seen.add(ident)
        emitted = utc(event["machine_utc"])
        if event["team_received_utc"] is None:
            continue
        delay = (utc(event["team_received_utc"]) - emitted).total_seconds() * 1000
        if delay < 0:
            raise ValueError("receipt precedes event")
        durations.append(delay)
    durations.sort()
    return {"scope": "operator_supplied_receipts", "events": len(seen), "received": len(durations),
            "missing": len(seen) - len(durations),
            "p50_ms": round(median(durations), 1) if durations else None,
            "p95_ms": round(durations[ceil(len(durations) * 0.95) - 1], 1) if durations else None}
