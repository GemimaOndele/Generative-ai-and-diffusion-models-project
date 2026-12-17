"""RespiraWorks blower bench: sensor agreement, not medical failure detection."""
import csv, hashlib, json, math, sys
from pathlib import Path
from statistics import mean
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"/"respiraworks_blower"
RESULT=ROOT/"results"/"rcs_respiraworks_blower.json"
HEADER=["t","p1_adc","patient","p2_adc","p2","p3_adc","p3","Q1"]
def verify():
    ref=json.loads(RESULT.read_text(encoding="utf-8"))
    groups={}
    for run in ref["runs"]:
        rpm=run["rpm"]
        raw=(DATA/f"flow-test-{rpm}rpm.csv").read_bytes()
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if blob!=run["blob"]:raise ValueError("source blob mismatch")
        reader=csv.reader(raw.decode("utf-8").splitlines())
        if next(reader)!=HEADER:raise ValueError("schema")
        rows=[list(map(float,row)) for row in reader]
        if len(rows)!=run["rows"] or not rows or any(len(r)!=8 or not all(math.isfinite(x) for x in r) for r in rows) or any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):raise ValueError("invalid rows")
        checks={"duration_s":rows[-1][0]-rows[0][0],"mean_p2_kpa":mean(r[4] for r in rows),"mean_p3_kpa":mean(r[6] for r in rows),"mean_q1_source_units":mean(r[7] for r in rows),"mean_abs_disagreement_kpa":mean(abs(r[6]-r[4]) for r in rows)}
        for k,v in checks.items():
            if not math.isclose(v,run[k],abs_tol=1e-6):raise ValueError(k)
        groups[rpm]=rows
    if sum(map(len,groups.values()))!=ref["total_rows"]:raise ValueError("row total")
    for fold in ref["folds"]:
        held=fold["held_rpm"];train=[r for rpm,rows in groups.items() if rpm!=held for r in rows];test=groups[held]
        offset=mean(r[6]-r[4] for r in train)
        checks={"train_rows":len(train),"test_rows":len(test),"offset_kpa":offset,"baseline_mae_kpa":mean(abs(r[6]-r[4]) for r in test),"adjusted_mae_kpa":mean(abs(r[6]-r[4]-offset) for r in test)}
        for k,v in checks.items():
            if not math.isclose(v,fold[k],abs_tol=1e-6):raise ValueError(k)
    for k in ("baseline","adjusted"):
        if not math.isclose(mean(f[k+"_mae_kpa"] for f in ref["folds"]),ref["macro_"+k+"_mae_kpa"],abs_tol=1e-6):raise ValueError("macro")
    return ref
if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
