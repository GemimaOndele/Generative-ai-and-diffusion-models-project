"""Causal-prefix baseline on the fictional equipment replay, not clinical inference.

No fitted parameters, no patient records, no time horizon extrapolation.
The fixed threshold is a demonstration index rule, not a manufacturer limit.
"""
import math
from collections import Counter

def forecast(values, horizon=2):
    if type(horizon) is not int or horizon not in (1, 2):
        raise ValueError("supported horizons: 1 or 2 replay points")
    recent = list(values)[-4:]
    result = {"scope":"synthetic_replay_only","method":"linear_prefix_baseline",
              "horizon_points":horizon,"index":None,"state":"gray","slope_per_point":None,
              "clinical_failure_probability":None}
    if len(recent)<3 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=100 for x in recent):
        return result
    slope=(recent[-1]-recent[0])/(len(recent)-1)
    estimate=max(0,min(100,recent[-1]+slope*horizon))
    result.update(index=round(estimate,2),state="red" if estimate>=75 else "orange" if estimate>=40 else "green",
                  slope_per_point=round(slope,3))
    return result

def evaluate(sequences):
    """Rolling-origin retrospective fixture check; future points only score predictions."""
    report={}
    for h in (1,2):
        errors={"linear":[],"persistence":[]}
        abstained=unknown=eligible=0
        confusion=Counter()
        for seq in sequences:
            for t in range(2,len(seq)-h):
                truth=seq[t+h]
                if truth is None:
                    unknown+=1
                    continue
                eligible+=1
                prediction=forecast(seq[:t+1],h)
                if prediction["index"] is None:
                    abstained+=1
                    continue
                errors["linear"].append(abs(prediction["index"]-truth))
                errors["persistence"].append(abs(seq[t]-truth))
                actual="red" if truth>=75 else "orange" if truth>=40 else "green"
                confusion[(actual,prediction["state"])]+=1
        scored=len(errors["linear"])
        tp=sum(n for (a,p),n in confusion.items() if a=="red" and p=="red")
        fn=sum(n for (a,p),n in confusion.items() if a=="red" and p!="red")
        report[str(h)]={"eligible":eligible,"scored":scored,"abstained":abstained,"unknown_target":unknown,
                         "coverage":scored/eligible if eligible else None,
                         "mae":{k:round(sum(v)/len(v),3) if v else None for k,v in errors.items()},
                         "critical_recall_scored_only":tp/(tp+fn) if tp+fn else None,
                         "confusion":[{"actual":a,"predicted":p,"count":n} for (a,p),n in sorted(confusion.items())]}
    return {"scope":"fixed_fictional_replay_retrospective","trained":False,"results":report,
            "limitations":"Tiny designed fixtures, no independent external test and no clinical validity."}
