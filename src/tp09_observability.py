"""TP09: événements LLM structurés, minimaux et corrélés (JSONL)."""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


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
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSONL invalide ligne {line_number}") from exc
            if not isinstance(event, dict):
                raise ValueError(f"événement JSONL non objet ligne {line_number}")
            if event.get("schema_version") != "tp09.llm_trace.v1":
                raise ValueError(f"schema_version inconnu ligne {line_number}")
            if not isinstance(event.get("request_id"), str) or not event["request_id"] or not isinstance(event.get("trace_id"), str) or not event["trace_id"] or event["request_id"] == event["trace_id"]:
                raise ValueError(f"identifiants de corrélation invalides ligne {line_number}")
            events.append(event)
    return events
