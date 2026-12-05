"""Read the pinned public AI4I CSV. No upload, network, or clinical interpretation."""
import csv
import hashlib
import io
import math
from pathlib import Path

SHA256 = "dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e"
FIELDS = ("Air temperature [K]", "Process temperature [K]", "Rotational speed [rpm]", "Torque [Nm]", "Tool wear [min]")
URL = "https://archive.ics.uci.edu/dataset/601/ai4i"

def read_ai4i_snapshot(path):
    with Path(path).open("rb") as f:
        data = f.read(2_000_001)
    if len(data) > 2_000_000 or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("unapproved AI4I content")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    if len(rows) != 10000:
        raise ValueError("unexpected row count")
    values = {k: [] for k in FIELDS}
    samples = []
    failures = 0
    for i, row in enumerate(rows):
        if row["Machine failure"] not in ("0", "1"):
            raise ValueError("invalid label")
        failures += int(row["Machine failure"])
        parsed = {k: float(row[k]) for k in FIELDS}
        if not all(math.isfinite(v) for v in parsed.values()):
            raise ValueError("invalid measurement")
        for k, v in parsed.items():
            values[k].append(v)
        if i < 12:
            samples.append({"record_id":i+1, "type":row["Type"], "measurements":parsed})
    return {"source":"AI4I 2020", "source_url":URL, "attribution":"Stephan Matzka (2020), AI4I 2020 Predictive Maintenance Dataset, UCI, DOI 10.24432/C5HS5C", "license":"CC BY 4.0", "sha256":SHA256,
            "scope":"industrial_synthetic_non_medical", "temporal":False, "rows":len(rows),
            "failure_labels":failures, "statistics":{k:{"min":min(v),"max":max(v),"mean":sum(v)/len(v)} for k,v in values.items()},
            "samples":samples, "actions":[]}
