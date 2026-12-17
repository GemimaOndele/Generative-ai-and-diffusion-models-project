""""TP09 dashboard metrics for minimized JSONL LLM traces (no prompt/answer data)."""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any, Iterable

from .tp09_observability import load_events


def _percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(quantile * len(ordered)) - 1)
    return round(ordered[index], 3)


def _number(event: dict[str, Any], key: str) -> float | None:
    value = event.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) and value >= 0 else None


def _validate_threshold(name: str, value: float | None, *, maximum: float | None = None) -> None:
    if value is None:
        return
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0
            or (maximum is not None and value > maximum)):
        if maximum is None:
            raise ValueError(f"{name} doit être un nombre fini positif ou nul")
        raise ValueError(f"{name} doit être compris entre 0 et {maximum}")


def build_dashboard(
    events: Iterable[dict[str, Any]],
    *,
    max_error_rate: float | None = None,
    max_p95_latency_ms: float | None = None,
) -> dict[str, Any]:
    """Aggregate observed events; never estimate missing tokens, costs or latency."""
    _validate_threshold("max_error_rate", max_error_rate, maximum=1)
    _validate_threshold("max_p95_latency_ms", max_p95_latency_ms)
    rows = list(events)
    if any(row.get("schema_version") != "tp09.llm_trace.v1" for row in rows):
        raise ValueError("schema_version inconnu dans les événements")
    total = len(rows)
    successes = [row for row in rows if row.get("status") == "ok"]
    failures = sum(1 for row in rows if row.get("status") == "error")
    abstentions = sum(1 for row in rows if row.get("status") == "abstain")
    refusals = sum(1 for row in rows if row.get("status") == "refused")
    blocked = sum(1 for row in rows if row.get("call_count") == 0)
    latencies = [value for row in successes if (value := _number(row, "latency_ms")) is not None]
    input_tokens = [_number(row, "input_tokens") for row in rows]
    output_tokens = [_number(row, "output_tokens") for row in rows]
    costs = [_number(row, "cost_eur") for row in rows]
    known_costs = [value for value in costs if value is not None]
    known_input = [value for value in input_tokens if value is not None and value.is_integer()]
    known_output = [value for value in output_tokens if value is not None and value.is_integer()]
    fallback_count = sum(
        1 for row in rows
        if "fallback" in str(row.get("decision") or "").lower()
    )
    error_rate = failures / total if total else None
    p95 = _percentile(latencies, 0.95)

    alerts: list[dict[str, Any]] = []
    if max_error_rate is not None and error_rate is not None and error_rate > max_error_rate:
        alerts.append({"type": "error_rate", "observed": round(error_rate, 6), "threshold": max_error_rate})
    if max_p95_latency_ms is not None and p95 is not None and p95 > max_p95_latency_ms:
        alerts.append({"type": "p95_latency_ms", "observed": p95, "threshold": max_p95_latency_ms})

    return {
        "schema_version": "tp09.dashboard.v1",
        "event_count": total,
        "success_count": len(successes),
        "error_count": failures,
        "abstain_count": abstentions,
        "refused_count": refusals,
        "blocked_before_call_count": blocked,
        "call_count": sum(1 for row in rows if row.get("call_count") == 1),
        "error_rate": round(error_rate, 6) if error_rate is not None else None,
        "fallback_count": fallback_count,
        "latency_success_ms": {
            "count": len(latencies),
            "p50": _percentile(latencies, 0.50),
            "p95": p95,
            "mean": round(statistics.fmean(latencies), 3) if latencies else None,
        },
        "tokens": {
            "input_sum_known": int(sum(known_input)) if known_input else None,
            "input_known_events": len(known_input),
            "input_unknown_events": total - len(known_input),
            "output_sum_known": int(sum(known_output)) if known_output else None,
            "output_known_events": len(known_output),
            "output_unknown_events": total - len(known_output),
        },
        "cost_eur": {
            "sum_known": round(sum(known_costs), 8) if known_costs else None,
            "known_events": len(known_costs),
            "unknown_events": total - len(known_costs),
            "complete": bool(total) and total == len(known_costs),
        },
        "run_count": len({row.get("run_id") for row in rows if row.get("run_id")}),
        "request_count": len({(row.get("run_id"), row["request_id"]) for row in rows if row.get("request_id")}),
        "alerts": alerts,
        "thresholds": {
            "max_error_rate": max_error_rate,
            "max_p95_latency_ms": max_p95_latency_ms,
        },
        "measurement_note": "Agrégats calculés sur les événements fournis ; coûts/tokens absents non estimés. Les événements décrivent les appels LLM et les blocages avant appel, pas les succès métier. Les statuts refused et abstain sont comptés séparément des erreurs. Le taux d’erreur reste un taux par événement. Les percentiles de latence portent sur les appels réussis uniquement et utilisent la méthode nearest-rank (rang ceil(p*n)). Le nombre d’appels ne compte que les événements portant explicitement call_count=1.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jsonl", help="fichier de traces TP09")
    parser.add_argument("--out", help="fichier JSON de sortie (stdout par défaut)")
    parser.add_argument("--max-error-rate", type=float)
    parser.add_argument("--max-p95-latency-ms", type=float)
    args = parser.parse_args()
    if args.max_error_rate is not None and not 0 <= args.max_error_rate <= 1:
        parser.error("--max-error-rate doit être compris entre 0 et 1")
    if args.max_p95_latency_ms is not None and args.max_p95_latency_ms < 0:
        parser.error("--max-p95-latency-ms doit être positif ou nul")
    report = build_dashboard(
        load_events(args.jsonl),
        max_error_rate=args.max_error_rate,
        max_p95_latency_ms=args.max_p95_latency_ms,
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 1 if report["alerts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
