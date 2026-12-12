"""Research only: classify recorded yVent bench configurations, not faults.
Use a checkout of MSwoboda/yvent at 7f7d40e23ba6de20127959ff4c31147003498679.
No raw files redistributed; no device commands or clinical inference.
"""
import json, re, sys
from pathlib import Path
from statistics import mean, pstdev

def run(root):
    rows=[]
    for p in sorted((root/"datasets/yvent_v3wPEEP").glob("*.csv")):
        m=re.search(r"v3w(5|10|20)(?:cmH2O)?PEEP_(\d+)cmH2O",p.name)
        if not m: raise ValueError("unexpected file")
        if int(m[2]) not in [40,60,80,100,120]: continue
        lines=p.read_bytes().strip().splitlines()
        a=[[float(v) for v in l.split(b",")] for l in lines if re.fullmatch(rb"-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?",l.strip())]
        if len(a)<100 or len(a)/len(lines)<.99: raise ValueError("quality failure")
        feat=[]
        for i in range(2):
            v=sorted(r[i] for r in a)
            feat.extend((mean(v),pstdev(v),v[int(.1*(len(v)-1))],v[int(.9*(len(v)-1))]))
        rows.append((int(m[1]),int(m[2]),feat,len(a)))
    labels=[5,10,20]
    groups=[40,60,80,100,120]
    if len(rows)!=15 or len({(r[0],r[1]) for r in rows})!=15: raise ValueError("incomplete matrix")
    cm=[[0]*3 for _ in labels]
    for g in groups:
        tr=[r for r in rows if r[1]!=g]
        te=[r for r in rows if r[1]==g]
        mu=[mean(r[2][i] for r in tr) for i in range(8)]
        sd=[pstdev(r[2][i] for r in tr) or 1 for i in range(8)]
        def scaled(r): return [(v-m)/s for v,m,s in zip(r[2],mu,sd)]
        centers=[[mean(scaled(r)[i] for r in tr if r[0]==c) for i in range(8)] for c in labels]
        for r in te:
            z=scaled(r)
            pred=min(range(3),key=lambda j:sum((v-w)**2 for v,w in zip(z,centers[j])))
            cm[labels.index(r[0])][pred]+=1
    return {"scope":"bench_only","confusion":cm,"accuracy":sum(cm[i][i] for i in range(3))/len(rows),"files":len(rows),"samples":sum(r[3] for r in rows)}
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
