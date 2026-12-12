"""Reproduce the MIMII industrial fan baseline; not a medical model.
Use the exact published CSV, downloaded separately from the pinned source.
No network, no dependencies, no changes to any live application.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, pstdev

SHA256="55d899f437884f8964193117c30760717cc0f62bc45ce5b021cf5bf350f63891"

def run(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA256:
        raise ValueError("unexpected source CSV digest")
    with path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        features=[name for name in reader.fieldnames if name.startswith("log_power_")]
        rows=[(r["recording_id"],int(r["label"]),r["split"],[float(r[k]) for k in features]) for r in reader]
    assert len(rows)==len({r[0] for r in rows})==70 and len(features)==16
    assert all(r[1] in (0,1) and all(math.isfinite(v) for v in r[3]) for r in rows)
    tr,va,te=([r for r in rows if r[2]==s] for s in ("training","validation","test"))
    assert [len(tr),len(va),len(te)]==[30,20,20] and sum(r[1] for r in tr)==0
    assert sum(r[1] for r in va)==sum(r[1] for r in te)==10
    mu=[mean(r[3][i] for r in tr) for i in range(16)]
    sig=[pstdev(r[3][i] for r in tr) or 1.0 for i in range(16)]
    em=mean(mean(r[3]) for r in tr)
    es=pstdev(mean(r[3]) for r in tr) or 1.0
    def spectral(r):
        return mean(((v-m)/s)**2 for v,m,s in zip(r[3],mu,sig))
    def baseline(r):
        return ((mean(r[3])-em)/es)**2
    def metrics(data,score,t):
        tp=tn=fp=fn=0
        for r in data:
            pred=score(r)>t
            if pred and r[1]: tp+=1
            elif pred: fp+=1
            elif r[1]: fn+=1
            else: tn+=1
        return dict(tp=tp,tn=tn,fp=fp,fn=fn,accuracy=(tp+tn)/len(data),
                    balanced_accuracy=(tp/(tp+fn)+tn/(tn+fp))/2,
                    recall=tp/(tp+fn),precision=tp/(tp+fp) if tp+fp else 0)
    def evaluate(score):
        scores=sorted(map(score,tr))
        candidates=[]
        for q in (.8,.85,.9,.95,.99):
            t=scores[math.ceil(q*len(scores))-1]
            candidates.append(dict(q=q,t=t,validation=metrics(va,score,t)))
        chosen=max(candidates,key=lambda x:(x["validation"]["balanced_accuracy"],x["q"]))
        p=[score(r) for r in te if r[1]]
        n=[score(r) for r in te if not r[1]]
        auc=sum(1 if a>b else .5 if a==b else 0 for a in p for b in n)/(len(p)*len(n))
        return dict(chosen,test=metrics(te,score,chosen["t"]),test_auc=auc)
    return dict(feature_names=features,means=mu,scales=sig,model=evaluate(spectral),baseline=evaluate(baseline))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path)
    print(json.dumps(run(p.parse_args().csv),indent=2))
