"""Offline pairwise reward learning from the approved eight-case study.
No LLM weight updates, no RL policy optimization, no automatic deployment.
Human-export mode and explicit synthetic self-test are separate.
"""
import math
import re
import unicodedata
from .preference_study import CASES,VERSION

TRAIN={"missing","future","inventory","vigilance","scope","feedback"}
TEST={"alert","latency"}

def features(text):
    t="".join(c for c in unicodedata.normalize("NFD",text.casefold()) if unicodedata.category(c)!="Mn")
    return [float(bool(re.search(p,t))) for p in (r"simul|fictif|rejeu",r"verifi|valid|revu|revue|control",r"autorise|humain",r"pas |non\b|aucun|sans ",r"donn|signal|mesur",r"risque|securite|probabilite")]+[min(len(t),240)/240]

def fit(export,synthetic=False):
    if export.get("version")!=VERSION or export.get("scope")!="synthetic_authored_candidates":
        raise ValueError("unexpected study version")
    if type(export.get("reviewer_accounts")) is not int or export["reviewer_accounts"]<3:
        raise ValueError("minimum three reviewer accounts required; independence must be checked separately")
    catalog={c[0]:c[1:] for c in CASES}
    rows=export.get("cases",[])
    if len(rows)!=len(catalog) or {r["id"] for r in rows}!=set(catalog):
        raise ValueError("incomplete study")
    pairs=[]
    for r in rows:
        key=r["id"]
        if (r["question"],r["A"],r["B"])!=catalog[key]:
            raise ValueError("unapproved candidate")
        counts=r["counts"]
        if set(counts)!={"A","B","tie"} or any(type(n) is not int or n<0 or n>export["reviewer_accounts"] for n in counts.values()) or sum(counts.values())>export["reviewer_accounts"] or counts["A"]+counts["B"]<3:
            raise ValueError("insufficient or invalid decisive votes")
        delta=[a-b for a,b in zip(features(r["A"]),features(r["B"]))]
        pairs.append((key,delta,counts["A"],counts["B"]))
    training=[r for r in pairs if r[0] in TRAIN]
    held=[r for r in pairs if r[0] in TEST]
    w=[0.0]*7
    def loss(dataset,weights):
        n=sum(a+b for _,_,a,b in dataset)
        total=0.
        for _,d,a,b in dataset:
            z=sum(x*y for x,y in zip(d,weights))
            total+=a*math.log1p(math.exp(-z))+b*math.log1p(math.exp(z))
        return total/n
    initial=loss(training,w)
    for _ in range(400):
        g=[.02*x for x in w]
        n=sum(a+b for _,_,a,b in training)
        for _,d,a,b in training:
            z=sum(x*y for x,y in zip(d,w))
            p=1/(1+math.exp(-z))
            for i,v in enumerate(d): g[i]+=((a+b)*p-a)*v/n
        w=[x-.2*y for x,y in zip(w,g)]
    return {"scope":"synthetic_algorithm_selftest" if synthetic else "human_vote_offline_reward_prototype",
            "reviewer_accounts":export["reviewer_accounts"],"independent_reviewers_verified":False,
            "train_cases":sorted(TRAIN),"test_cases":sorted(TEST),"weights":w,"train_loss_before":initial,
            "train_loss_after":loss(training,w),"test_log_loss":loss(held,w),"test_uniform_log_loss":math.log(2),
            "llm_weights_changed":False,"rl_policy_trained":False,"deployment_approved":False}

def selftest():
    # Deterministic generated votes; never written to Neon or counted as human.
    cases=[]
    for i,(k,q,a,b) in enumerate(CASES):
        choice=(4,1) if i%2==0 else (1,4)
        cases.append({"id":k,"question":q,"A":a,"B":b,"counts":{"A":choice[0],"B":choice[1],"tie":0}})
    return fit({"version":VERSION,"scope":"synthetic_authored_candidates","reviewer_accounts":5,"cases":cases},True)


def readiness(export):
    counts=[row["counts"] for row in export["cases"]]
    decisive=sum(c["A"]+c["B"] for c in counts)
    return {"scope":"actual_recorded_account_votes","reviewer_accounts":export["reviewer_accounts"],
            "total_votes":sum(sum(c.values()) for c in counts),"decisive_votes":decisive,
            "ready_cases":sum(c["A"]+c["B"]>=3 for c in counts),"total_cases":len(counts),
            "minimum_reviewers":3,"minimum_decisive_per_case":3,
            "ready_for_offline_fit":export["reviewer_accounts"]>=3 and all(c["A"]+c["B"]>=3 for c in counts),
            "independent_reviewers_verified":False,"llm_weights_changed":False,"deployment_approved":False}

# The cached candidate is reproducible from persisted vote aggregates; not a deployed policy.
from functools import lru_cache
import json
@lru_cache(maxsize=1)
def _candidate(serialized):
    return fit(json.loads(serialized))

def candidate(export):
    if not readiness(export)["ready_for_offline_fit"]:
        return None
    return _candidate(json.dumps(export,sort_keys=True,separators=(",",":")))
