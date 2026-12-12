"""TP09: événements LLM structurés, minimaux et corrélés (JSONL)."""
from __future__ import annotations

import json
import math
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

SCHEMA_VERSION = "tp09.llm_trace.v1"
EVENT_FIELDS = frozenset({
    "schema_version", "timestamp_utc", "run_id", "request_id", "trace_id",
    "case_id", "strategy", "model", "model_version", "provider", "latency_ms",
    "call_count", "status", "error_type", "input_tokens", "output_tokens",
    "cost_eur", "decision",
})
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@+\-]{0,127}", re.ASCII)


def validate_event(event: Any) -> None:
    """Contrat fermé du journal opérationnel, sans valeur brute dans les erreurs."""
    if not isinstance(event, dict):
        raise ValueError("événement JSONL non objet")
    if event.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("schema_version inconnu")
    if set(event) != EVENT_FIELDS:
        raise ValueError("champs JSONL non conformes")
    for key in ("run_id", "request_id", "trace_id", "case_id", "model",
                "model_version", "provider"):
        value = event[key]
        if not isinstance(value, str) or not LABEL.fullmatch(value):
            raise ValueError(f"{key} invalide")
    if event["request_id"] == event["trace_id"]:
        raise ValueError("request_id distinct de trace_id requis")
    stamp = event["timestamp_utc"]
    if not isinstance(stamp, str) or not stamp.endswith("+00:00"):
        raise ValueError("timestamp_utc invalide")
    try:
        datetime.fromisoformat(stamp)
    except ValueError:
        raise ValueError("timestamp_utc invalide") from None
    if event["strategy"] not in ("mono_a", "mono_b", "cascade_a_b", "routing_a_b"):
        raise ValueError("strategy invalide")
    if event["decision"] not in ("mono_a", "mono_b", "try_a", "fallback_to_b",
                                  "route_to_a", "route_to_b", "routing_a_b"):
        raise ValueError("decision invalide")
    if event["status"] not in ("ok", "error", "abstain"):
        raise ValueError("status invalide")
    error = event["error_type"]
    if error is not None and (not isinstance(error, str) or not LABEL.fullmatch(error)):
        raise ValueError("error_type invalide")
    if type(event["call_count"]) is not int or event["call_count"] != 1:
        raise ValueError("call_count invalide")
    for key in ("latency_ms", "input_tokens", "output_tokens"):
        value = event[key]
        if value is not None and (type(value) is not int or not 0 <= value <= 2**53-1):
            raise ValueError(f"{key} invalide")
    cost = event["cost_eur"]
    if cost is not None and (type(cost) not in (int, float)
                             or not 0 <= cost <= 2**53-1 or not math.isfinite(cost)):
        raise ValueError("cost_eur invalide")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("clé JSON dupliquée")
        result[key] = value
    return result


class JsonlTraceSink:
    """Persiste uniquement des métadonnées allowlistées, jamais prompt/réponse."""

    def __init__(self, path: str | Path, run_id: str | None = None):
        self.path = Path(path)
        self.run_id = run_id or str(uuid.uuid4())
        self._lock = threading.Lock()

    def __call__(self, trace: Any) -> None:
        request_id = getattr(trace, "request_id", None)
        if not isinstance(request_id, str) or not request_id or request_id == trace.trace_id:
            raise ValueError("request_id distinct de trace_id requis")
        event: Dict[str, Any] = {
            "schema_version": "tp09.llm_trace.v1",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "run_id": self.run_id,
            "request_id": request_id,
            "trace_id": trace.trace_id,
            "case_id": trace.case_id,
            "strategy": trace.strategy,
            "model": trace.model,
            "model_version": trace.model_version,
            "provider": trace.provider,
            "latency_ms": trace.latency_ms,
            "call_count": trace.call_count,
            "status": trace.status,
            "error_type": trace.error_type,
            "input_tokens": trace.input_tokens,
            "output_tokens": trace.output_tokens,
            "cost_eur": trace.cost_eur,
            "decision": trace.decision,
            # Pas d’empreintes de contenu dans le journal opérationnel : elles
            # pourraient permettre une recherche par dictionnaire sur des entrées courtes.
        }
        validate_event(event)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=False, allow_nan=False)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(line + "\n")


def load_events(path: str | Path) -> list[dict[str, Any]]:
    """Charge les événements JSONL sans compléter les mesures absentes."""
    events = []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                event = json.loads(line, object_pairs_hook=_unique_object)
            except ValueError:
                raise ValueError(f"JSONL invalide ligne {line_number}") from None
            try:
                validate_event(event)
            except ValueError as exc:
                raise ValueError(f"{exc} ligne {line_number}") from None
            events.append(event)
    return events
