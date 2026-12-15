"""TP09: événements LLM structurés, minimaux et corrélés (JSONL)."""
from __future__ import annotations

import json
import math
import os
import stat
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


# Explicit versioned fixture identifiers (TP04 and RCS-61); not a general ID regex.
SYNTHETIC_CASE_IDS = frozenset({
    "T01", "T02", "T03", "T04", "T05", "T06", "T07", "T08", "T09", "T10",
    "M01", "M02", "M03", "M04", "M05",
})
BLOCKED_REASONS = {
    "transfer_blocked": "refused",
    "model_not_configured": "error",
    "model_b_missing": "abstain",
    "max_calls_per_case_reached": "abstain",
    "budget_exceeded": "abstain",
    "budget_exceeded_forecast": "abstain",
    "cost_nd_with_cap": "abstain",
}


def validate_event(event: Any) -> None:
    """Contrat fermé du journal opérationnel, sans valeur brute dans les erreurs."""
    if not isinstance(event, dict):
        raise ValueError("événement JSONL non objet")
    if event.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("schema_version inconnu")
    if set(event) != EVENT_FIELDS:
        raise ValueError("champs JSONL non conformes")
    count = event["call_count"]
    if type(count) is not int or count not in (0, 1):
        raise ValueError("call_count invalide")
    if not isinstance(event["case_id"], str) or event["case_id"] not in SYNTHETIC_CASE_IDS:
        raise ValueError("case_id hors workload synthétique")
    for key in ("run_id", "request_id", "trace_id", "model", "model_version", "provider"):
        if (count == 0 and key in ("model", "model_version", "provider")
                and event["error_type"] in ("model_not_configured", "model_b_missing")
                and event[key] is None):
            continue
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
    decisions = ("mono_a", "mono_b", "try_a", "fallback_to_b", "route_to_a", "route_to_b", "routing_a_b")
    if count == 0:
        decisions += ("transfer_blocked", "model_not_configured")
    if event["decision"] not in decisions:
        raise ValueError("decision invalide")
    if event["status"] not in ("ok", "error", "abstain", "refused"):
        raise ValueError("status invalide")
    error = event["error_type"]
    if error is not None and (not isinstance(error, str) or not LABEL.fullmatch(error)):
        raise ValueError("error_type invalide")
    if count == 0:
        if not isinstance(error, str) or BLOCKED_REASONS.get(error) != event["status"]:
            raise ValueError("statut/motif de blocage invalide")
        if type(event["latency_ms"]) is not int or event["latency_ms"] != 0:
            raise ValueError("latence avant appel invalide")
        if any(event[key] is not None for key in ("input_tokens", "output_tokens", "cost_eur")):
            raise ValueError("mesures avant appel non autorisées")
        if event["decision"] in ("transfer_blocked", "model_not_configured") and event["decision"] != error:
            raise ValueError("décision/motif incohérent")
        identities = [event[key] for key in ("model", "model_version", "provider")]
        if any(value is None for value in identities) and not all(value is None for value in identities):
            raise ValueError("identité modèle partielle")
    elif event["status"] == "refused":
        raise ValueError("refus avant appel exige call_count=0")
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

    def __init__(self, path: str | Path, run_id: str | None = None, *,
                 max_bytes: int = 1024 * 1024, backup_count: int = 3):
        if type(max_bytes) is not int or not 1 <= max_bytes <= 100 * 1024 * 1024:
            raise ValueError("max_bytes invalide")
        if type(backup_count) is not int or not 1 <= backup_count <= 10:
            raise ValueError("backup_count invalide")
        self.path = Path(path).absolute()
        self.run_id = run_id or str(uuid.uuid4())
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        self._lock = threading.Lock()

    @staticmethod
    def _file_info(path):
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("fichier de traces non régulier ou lien")
        if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise PermissionError("fichier de traces non privé")
        return info

    def _private_directory(self):
        directory = self.path.parent.resolve()
        project = Path(__file__).resolve().parents[1]
        if directory == project or project in directory.parents or any(
            (parent / ".git").exists() for parent in (directory, *directory.parents)
        ):
            raise ValueError("journal interdit dans un dépôt Git")
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = directory.stat()
        if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise PermissionError("répertoire de traces non privé")
        return directory / self.path.name

    def _append(self, data: bytes):
        if len(data) > self.max_bytes:
            raise ValueError("événement supérieur à max_bytes")
        path = self._private_directory()
        # Single owning writer required: lock is per sink, not inter-process.
        current = self._file_info(path)
        backups = [path.with_name(f"{path.name}.{i}") for i in range(1, self.backup_count + 1)]
        for backup in backups:
            self._file_info(backup)
        if current is not None and current.st_size + len(data) > self.max_bytes:
            for index in range(len(backups) - 1, 0, -1):
                if self._file_info(backups[index - 1]) is not None:
                    os.replace(backups[index - 1], backups[index])
            os.replace(path, backups[0])
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(path, flags, 0o600)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("fichier de traces non régulier ou lien")
            if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
                raise PermissionError("fichier de traces non privé")
            with os.fdopen(fd, "ab", closefd=False) as stream:
                stream.write(data)
        finally:
            os.close(fd)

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
        line = json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n"
        with self._lock:
            self._append(line.encode("utf-8"))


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
