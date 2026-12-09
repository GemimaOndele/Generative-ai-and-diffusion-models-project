"""Read versioned experimental results, without claiming new experiments.

Only public aggregate evidence is exposed. yVent raw-data rights are not
separately established; no raw files are imported by this module.
"""
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]/"experiments"/"results"

def _load(filename):
    with (ROOT/filename).open("rb") as f:
        raw=f.read(100_001)
    if len(raw)>100_000:
        raise ValueError("research evidence too large")
    return json.loads(raw),hashlib.sha256(raw).hexdigest()

def _metric(key,label,value,unit):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0:
        raise ValueError("invalid result")
    return {"key":key,"label":label,"value":value,"unit":unit}

def _mimii():
    obj,sha=_load("rcs_mimii_spectral_baseline.json")
    if obj["scope"]!="industrial_fan_id_06_non_medical":
        raise ValueError("MIMII scope")
    split=obj["split"]
    if any(type(split[k]) is not int or split[k]<=0 for k in ("training","validation","test")):
        raise ValueError("MIMII split")
    test=obj["model"]["test"]
    baseline=obj["baseline"]["test"]
    def accuracy(d):
        parts=[d[k] for k in ("tp","tn","fp","fn")]
        if any(type(n) is not int or n<0 for n in parts) or sum(parts)!=split["test"]:
            raise ValueError("MIMII confusion")
        calculated=(d["tp"]+d["tn"])/sum(parts)
        if not math.isclose(calculated,d["accuracy"]):
            raise ValueError("MIMII accuracy")
        return 100*calculated
    auc=obj["model"]["test_auc"]
    if not 0<=auc<=1:
        raise ValueError("MIMII AUROC")
    return {"id":"mimii","title":"MIMII · expérience acoustique industrielle",
            "source":"versioned_research_evidence","sha256":sha,
            "revision":obj["source"]["revision"],"license":obj["source"]["license"],
            "scope":"Enregistrements d'un ventilateur industriel ; aucune panne médicale validée.",
            "metrics":[_metric("mimii_test","Enregistrements de test MIMII",split["test"],"count"),
                       _metric("mimii_accuracy","Accuracy MIMII · test",accuracy(test),"percent"),
                       _metric("mimii_baseline","Accuracy baseline MIMII",accuracy(baseline),"percent"),
                       _metric("mimii_auc","AUROC MIMII · test",auc,"ratio")]}

def _yvent():
    obj,sha=_load("rcs_yvent_bench_configuration.json")
    if obj["scope"]!="bench_configuration_classification_not_failure_prediction":
        raise ValueError("yVent scope")
    files=obj["samples"];folds=obj["folds"]
    if not files or len(files)!=len(folds) or any(type(r["n"]) is not int or r["n"]<=0 for r in files):
        raise ValueError("yVent sample count")
    rows=sum(r["n"] for r in files)
    if rows!=obj["total_samples"]:
        raise ValueError("yVent row count")
    accuracy=sum(r["actual"]==r["predicted"] for r in folds)/len(folds)
    if not math.isclose(accuracy,obj["accuracy"]) or any(r["actual"] not in obj["classes"] or r["predicted"] not in obj["classes"] for r in folds):
        raise ValueError("yVent accuracy")
    return {"id":"yvent","title":"yVent · banc d'essai ventilatoire",
            "source":"versioned_research_evidence","sha256":sha,
            "revision":obj["source"]["revision"],
            "license":"Résultats agrégés ; droits spécifiques des fichiers bruts non établis.",
            "scope":"Classification des configurations du banc d'essai, pas prédiction de panne.",
            "metrics":[_metric("yvent_rows","Observations yVent retenues",rows,"count"),
                       _metric("yvent_files","Enregistrements yVent évalués",len(files),"count"),
                       _metric("yvent_accuracy","Accuracy yVent · configurations",round(100*accuracy,2),"percent")]}

def _respiraworks():
    obj,sha=_load("rcs_respiraworks_blower.json")
    if obj["scope"]!="respiraworks_blower_bench_sensor_agreement_not_fault_prediction" or obj["clinical_validation"] is not False or obj["fault_labels"] is not False:
        raise ValueError("RespiraWorks scope")
    runs=obj["runs"];folds=obj["folds"]
    if {r["rpm"] for r in runs}!={21818,24000,26666} or len(runs)!=3 or len(folds)!=3 or sum(r["rows"] for r in runs)!=obj["total_rows"]:
        raise ValueError("RespiraWorks counts")
    for key in ("baseline","adjusted"):
        if not math.isclose(sum(f[key+"_mae_kpa"] for f in folds)/3,obj["macro_"+key+"_mae_kpa"],abs_tol=1e-6):
            raise ValueError("RespiraWorks MAE")
    return {"id":"respiraworks","title":"RespiraWorks · cohérence des capteurs d'un souffleur",
            "source":"versioned_research_evidence","sha256":sha,"revision":obj["source"]["revision"],
            "license":"Apache-2.0 (dépôt source)","scope":"Banc de caractérisation d'un prototype de respirateur ; trois vitesses, sans labels de panne ni patient.",
            "metrics":[_metric("respiraworks_rows","Observations RespiraWorks",obj["total_rows"],"count"),
                       _metric("respiraworks_runs","Enregistrements de banc",len(runs),"count"),
                       _metric("respiraworks_mae","MAE capteurs sans correction (kPa)",obj["macro_baseline_mae_kpa"],"kPa"),
                       _metric("respiraworks_adjusted_mae","MAE après correction de biais (kPa)",obj["macro_adjusted_mae_kpa"],"kPa")]}

def research_evidence():
    result=[]
    for reader in (_mimii,_yvent,_respiraworks):
        try:
            result.append(reader())
        except (OSError,ValueError,TypeError,KeyError,ZeroDivisionError):
            # Missing/corrupt reports are not converted into benchmark scores.
            continue
    return result
