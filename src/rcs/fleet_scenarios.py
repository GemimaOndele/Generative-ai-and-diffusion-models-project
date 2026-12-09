"""Aligned, reproducible synthetic scenarios, not measurements of actual medical devices."""
import base64
import hashlib
import json
import random
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path
from .equipment_monitor import DEVICES
from .multimodal_training_lab import MODALITIES,LABELS,sample,_fit,_predict
from .multimodal_demo import atomic_write,json_write
from .synthetic_horizon import forecast_case,evaluate as evaluate_horizons

CRITICAL_FOCUS=frozenset({"SIM-001","SIM-002","SIM-006","SIM-007"})
VARIANTS=3
TRAIN_VARIANTS=(0,1)
TEST_VARIANTS=(2,)
def scenario_descriptor(device,label,variant):
    ids=[d[0] for d in DEVICES]
    if device not in ids or label not in LABELS or type(variant) is not int or not 0<=variant<VARIANTS:
        raise ValueError("invalid scenario")
    index=ids.index(device)
    seed=3000000+1000000*index+100000*LABELS.index(label)+variant
    rng=random.Random(seed)
    severity=[.14,.48,.85][LABELS.index(label)]+rng.uniform(-.10,.10)
    return {"id":f"{device}-{label}-{variant}","device":device,"family":DEVICES[index][1],
            "device_index":index,"label":label,"variant":variant,"seed":seed,"severity":severity,
            "split":"train" if variant in TRAIN_VARIANTS else "test","priority":device in CRITICAL_FOCUS}

def _raw(desc,modality):
    return sample(modality,desc["label"],desc["split"],desc["variant"],scenario=desc)

def descriptors(split=None):
    return [scenario_descriptor(d[0],label,v) for d in DEVICES for label in LABELS
            for v in range(VARIANTS) if split is None or ("train" if v in TRAIN_VARIANTS else "test")==split]

@lru_cache(maxsize=len(MODALITIES))
def fitted(modality):
    if modality not in MODALITIES:raise ValueError("modality")
    rows=[_raw(d,modality) for d in descriptors("train")]
    return _fit(rows)

def fusion(predictions):
    # Missing or contradictory modal evidence is not silently interpreted as normal.
    if len(predictions)!=len(MODALITIES) or any(p not in LABELS for p in predictions):
        return "gray"
    counts=Counter(predictions)
    label,n=counts.most_common(1)[0]
    return label if n>=5 else "gray"

def catalogue():
    return {"scope":"synthetic_aligned_fleet","devices":[{"id":d[0],"family":d[1],"service":d[2],"priority":d[0] in CRITICAL_FOCUS} for d in DEVICES],
            "modalities":list(MODALITIES),"labels":list(LABELS),"variants":VARIANTS,
            "scenarios":len(descriptors()),"train_scenarios":len(descriptors("train")),
            "test_scenarios":len(descriptors("test")),"objects":len(descriptors())*len(MODALITIES)}

def scenario(device,label,variant):
    d=scenario_descriptor(device,label,variant)
    rows=[]
    for modality in MODALITIES:
        row=_raw(d,modality)
        raw=row.pop("raw")
        model=fitted(modality)
        rows.append(dict(row,base64=base64.b64encode(raw).decode("ascii"),
                         predictions={m:_predict(row["features"],model,m) for m in ("centroid","gaussian_nb")}))
    return {"scope":"synthetic_aligned_fleet","scenario":d,"modalities":rows,
            "fusion":{m:fusion([r["predictions"][m] for r in rows]) for m in ("centroid","gaussian_nb")},
            "clinical_validation":False,"llm_weights_changed":False,"forecast":forecast_case(d),
            "evaluation_status":"held_out_test" if d["split"]=="test" else "training_example_not_evaluation"}

@lru_cache(maxsize=1)
def evaluate():
    methods=("centroid","gaussian_nb")
    matrix={m:[[0]*4 for _ in LABELS] for m in methods}
    per={mod:{m:0 for m in methods} for mod in MODALITIES}
    test=descriptors("test")
    for d in test:
        r=scenario(d["device"],d["label"],d["variant"])
        for m in methods:
            pred=r["fusion"][m];matrix[m][LABELS.index(d["label"])][(*LABELS,"gray").index(pred)]+=1
            for row in r["modalities"]:per[row["modality"]][m]+=row["predictions"][m]==d["label"]
    return {"scope":"synthetic_aligned_fleet","test_scenarios":len(test),
            "columns":[*LABELS,"gray"],"rows":list(LABELS),
            "fusion":{m:{"confusion":matrix[m],"accuracy":sum(matrix[m][i][i] for i in range(3))/len(test),
                         "abstentions":sum(row[3] for row in matrix[m])} for m in methods},
            "modality_accuracy":{mod:{m:per[mod][m]/len(test) for m in methods} for mod in MODALITIES},"horizon_evaluation":evaluate_horizons()}

def materialize(root):
    """Actual separate Bronze bytes, Silver validated metadata and Gold prediction reports."""
    root=Path(root)
    for d in descriptors():
        r=scenario(d["device"],d["label"],d["variant"])
        for row in r["modalities"]:
            raw=base64.b64decode(row.pop("base64"),validate=True)
            if hashlib.sha256(raw).hexdigest()!=row["sha256"]:raise ValueError("integrity")
            path=root/"bronze"/row["sha256"]
            if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:raise ValueError("bronze integrity")
            if not path.exists():atomic_write(path,raw)
            json_write(root/"silver"/(row["id"]+".json"),{k:v for k,v in row.items() if k!="predictions"})
        json_write(root/"gold"/(d["id"]+".json"),r)
    json_write(root/"gold"/"evaluation.json",evaluate())
    return catalogue()
