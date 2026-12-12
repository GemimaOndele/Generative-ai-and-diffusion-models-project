"""RCS-90: separate hypothetical sensitivity from the unchanged actual ledgers.

Read only. No accounting entry, financial approval or live inference.
"""
from pathlib import Path
from decimal import Decimal
import json
from tools.rcs65_business_case import load_assumptions, compute_scenario, SCENARIOS
from tools.rcs90_finops import summarize

ROOT = Path(__file__).resolve().parents[1]
ASSUMPTIONS = ROOT / "planning/rcs90_hypothetical_scenarios.json"

def report(assumptions=ASSUMPTIONS, costs=ROOT/"planning/rcs90_costs.csv",
           worklogs=ROOT/"planning/rcs90_worklogs.csv"):
    raw=json.loads(Path(assumptions).read_text(encoding="utf-8"))
    if raw.get("scope")!="illustrative_only_not_budget_approval":
        raise ValueError("Hypothetical scope required")
    if set(raw.get("scenarios",{}))!=set(SCENARIOS):
        raise ValueError("Three scenarios required")
    for rows in raw["scenarios"].values():
        if set(rows)!={f"H-{i:02}" for i in range(1,10)} or any(
            x.get("status")!="hypothèse" for x in rows.values()
        ):
            raise ValueError("Only complete explicit hypothetical inputs are allowed")
    assumptions=load_assumptions(str(assumptions))
    output={}
    for name in SCENARIOS:
        inputs=assumptions[name]
        result=compute_scenario(inputs)
        volume,delta,minutes,hourly,variable,fixed,setup,horizon=(
            inputs[f"H-{i:02}"].value for i in range(1,9))
        # Break-even monthly task volume over the selected horizon.
        break_even=None
        if result["roi"]!="ND":
            margin=delta*minutes/Decimal(60)*hourly-variable
            if margin>0:
                from decimal import ROUND_CEILING
                break_even=int(((fixed+setup/horizon)/margin).to_integral_value(rounding=ROUND_CEILING))
        output[name]={"inputs":{k:str(v.value) for k,v in inputs.items()},
                      "projection":result,"break_even_tasks_per_month":break_even}
    return {"scope":"illustrative_only_not_budget_approval","actual_ledgers":summarize(costs,worklogs),
            "hypothetical_scenarios":output,"financial_claim":False,"decision":"REVIEW_REQUIRED",
            "limits":"No measured task volume, quality uplift, labor rate or provider price. No actual cash saving or approved budget inferred."}

if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,indent=2))
