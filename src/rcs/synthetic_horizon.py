"""Train an academic failure-index forecast on generated hourly trajectories only."""
import math
import random
from functools import lru_cache

HORIZONS=(6,24,168,720)
def trajectory(seed,label):
    if label not in ("green","orange","red"):raise ValueError("state")
    rng=random.Random(seed)
    start={"green":.25,"orange":.52,"red":.85}[label]+rng.uniform(-.08,.08)
    drift=rng.choice((0.,.0004,.0015,.004,.014,.035))
    recent=[max(0,min(1,start-drift*(5-i)+rng.gauss(0,.015))) for i in range(6)]
    current=recent[-1]
    slope=(current-recent[0])/5
    features=[current,slope*20,(max(recent)-min(recent))*3]
    if label=="red" or current>=.75:return features,0
    x=current
    event=None
    for hour in range(1,721):
        x=max(0,min(1,x+drift+rng.gauss(0,.012)))
        if x>=.75:
            event=hour
            break
    return features,event

def dataset(split):
    if split not in ("train","test"):raise ValueError("split")
    base=20_000_000 if split=="train" else 30_000_000
    n=160 if split=="train" else 64
    return [(base+j*1000+i,*trajectory(base+j*1000+i,label))
            for j,label in enumerate(("green","orange")) for i in range(n)]

def sigmoid(x):
    return 1/(1+math.exp(-max(-40,min(40,x))))

@lru_cache(maxsize=1)
def fit():
    train=dataset("train")
    weights=[]
    for h in HORIZONS:
        w=[0.0]*4
        for _ in range(180):
            grad=[0.0]*4
            for _,x,event in train:
                z=[1.,*x];y=float(event is not None and 0<event<=h)
                error=sigmoid(sum(a*b for a,b in zip(w,z)))-y
                for i,v in enumerate(z):grad[i]+=error*v/len(train)
            w=[a-.6*(b+.003*a) for a,b in zip(w,grad)]
        weights.append(w)
    return tuple(tuple(w) for w in weights)

def probabilities(features):
    prev=0.0;out=[]
    for weights in fit():
        p=sigmoid(sum(a*b for a,b in zip(weights,[1.,*features])))
        prev=max(prev,p);out.append(prev)
    return out

@lru_cache(maxsize=1)
def evaluate():
    test=dataset("test")
    accum=[{"brier":0.0,"events":0,"true_positive":0,"false_negative":0} for _ in HORIZONS]
    for _,x,event in test:
        for i,(h,p) in enumerate(zip(HORIZONS,probabilities(x))):
            y=int(event is not None and 0<event<=h)
            a=accum[i];a["brier"]+=(p-y)**2;a["events"]+=y
            a["true_positive"]+=int(y and p>=.5);a["false_negative"]+=int(y and p<.5)
    return {"scope":"synthetic_hourly_trajectories","train":len(dataset("train")),"test":len(test),
            "horizons":[dict(a,hours=h,brier=a["brier"]/len(test),recall=a["true_positive"]/a["events"] if a["events"] else None) for h,a in zip(HORIZONS,accum)],
            "clinical_validation":False}

def forecast_case(desc):
    # A separate illustrative trajectory, conditioned on the chosen synthetic state.
    x,event=trajectory(40_000_000+desc["seed"],desc["label"])
    observed=event==0
    return {"scope":"synthetic_hourly_trajectories","already_critical":observed,
            "horizons":[{"hours":h,"probability":None if observed else p} for h,p in zip(HORIZONS,probabilities(x))],
            "priority":desc["priority"],"clinical_validation":False,"not_live_forecast":True}
