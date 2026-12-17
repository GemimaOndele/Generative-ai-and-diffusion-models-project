"""Read-only preflight for authorized industrial AI4I batches.

Uses the canonical V1 validation, emits only aggregate counts/codes, never
raw rejected content. Does not ingest, certify provenance, or detect clinical
failure. The caller must provide a verified source registry record.
"""
from collections import Counter
from .ingestion import CONTRACT, SOURCE_AI4I, validate_row

OPTIONAL = frozenset({"Product ID", "TWF", "HDF", "PWF", "OSF", "RNF"})
REQUIRED = frozenset(CONTRACT)
MAX_ROWS = 10000

def inspect_batch(rows, source):
    if not isinstance(source, dict) or any(source.get(k) != SOURCE_AI4I[k]
                                           for k in ("id", "url", "licence", "categorie")):
        return {"decision": "BLOCKED", "reason": "source_not_registered",
                "counts": {}, "clinical_use": False}
    if not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= MAX_ROWS:
        return {"decision": "BLOCKED", "reason": "batch_size_or_type",
                "counts": {}, "clinical_use": False}
    counts = Counter({"accepted": 0, "rejected": 0, "duplicate": 0})
    reasons = Counter()
    seen = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not REQUIRED <= set(row) or set(row) - REQUIRED - OPTIONAL:
            counts["rejected"] += 1
            reasons["schema_mismatch"] += 1
            continue
        if any(type(row[k]) not in (str, int, float) or
               (isinstance(row[k], str) and len(row[k]) > 128) for k in REQUIRED):
            counts["rejected"] += 1
            reasons["invalid_value_type"] += 1
            continue
        rec, err = validate_row(row, i)
        if err:
            counts["rejected"] += 1
            reasons["invalid_or_inconsistent_value"] += 1
            continue
        key = (rec["type"], rec["cle_source"])
        if key in seen:
            counts["duplicate"] += 1
            reasons["duplicate_key"] += 1
            continue
        seen.add(key)
        counts["accepted"] += 1
    return {"decision": "REVIEW" if counts["rejected"] or counts["duplicate"] else "PREFLIGHT_OK",
            "counts": dict(counts), "reason_counts": dict(reasons),
            "clinical_use": False, "ingested": False,
            "limitations": "Metadata and V1 row checks only; authorization, file hash, split and drift require separate evidence."}
