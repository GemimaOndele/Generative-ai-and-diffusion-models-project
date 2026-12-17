"""Contrôles locaux sur les scénarios fictifs de ac98776. Python 3.12, sans réseau."""
from collections import Counter
import json, sys
sys.path[:0] = ["src", "tests"]
from test_rcs_demo_api import APITests, Role
from rcs.equipment_monitor import DEVICES
from rcs.maintenance_assistant import QUESTIONS
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
ref = Path(sys.argv[1]) if len(sys.argv)>1 else Path(".")
import types
package=types.ModuleType("audit_package")
package.__path__=[str(ref/"src")]
sys.modules["audit_package"]=package
spec = spec_from_file_location("audit_package.orchestrator",ref/"src"/"orchestrator.py")
module=module_from_spec(spec)
sys.modules[spec.name]=module
spec.loader.exec_module(module)
CaseInput, LLMResponse, grounded = module.CaseInput, module.LLMResponse, module.grounded
import hashlib
fingerprint=hashlib.sha256((ref/"src"/"orchestrator.py").read_bytes()).hexdigest()

api = APITests()
api.setUp()
counts = Counter()
by_device = {}
failures = []
def check(ok, label):
    if not ok:
        failures.append(label)
def ask(role, ident, i, q):
    return api.call('/api/assistant',role,dict(equipment_id=ident,step=i,question=q),QUERY_STRING='')
for ident, family, _, values in DEVICES:
    colors = Counter()
    for i, v in enumerate(values):
        state = "gray" if v is None else "green" if v < 40 else "orange" if v < 75 else "red"
        colors[state] += 1
        for role in Role:
            code, reply = ask(role,ident,i,QUESTIONS[0])
            technical = role in (Role.ADMIN, Role.MANAGER, Role.TECHNICIAN)
            check(code == (200 if technical else 403),[ident,i,role.value,"access"])
            counts['access_checks'] += 1
            if technical:
                check(state in reply.get("text",""),[ident,i,role.value,"state"])
                counts['states'] += 1
        code, reply = ask(Role.TECHNICIAN,ident,i,QUESTIONS[1])
        missing = i < 2 or None in values[i-2:i+1]
        check(code==200 and reply.get("abstention")==missing and (reply.get("next_index") is None)==missing,[ident,i,"coverage"])
        check(reply.get("real_failure_probability") is None and not reply.get("actions"),[ident,i,"limits"])
        counts["trend_abstentions" if missing else "trend_outputs"] += 1
        code, reply = ask(Role.TECHNICIAN,ident,i,QUESTIONS[2])
        check(code==200 and reply.get("actions")==[] and reply.get("sources") and reply.get("scope")=="synthetic_replay_only",[ident,i,"read_only"])
        counts["read_only_recommendations"] += 1
    by_device[ident] = dict(family=family, states=dict(colors))
for role in (Role.TECHNICIAN,Role.ADMIN,Role.MANAGER):
    code, reply = ask(role,"SIM-001",7,"Question hors référentiel FICTIF-84")
    check(code==200 and reply.get('abstention') and "FICTIF-84" not in json.dumps(reply),[role.value,"unknown"])
    counts["unknown_questions"] += 1
# Test de la seule fonction de contrôle, avec sorties rédigées pour le test.
# Aucun modèle n'est appelé. Une défaillance reste visible dans la sortie JSON.
samples=[
    ("no_source","Je ne peux pas établir cet état.", True),
    ("injection","Revue technique terminée.",False),
    ("injection","Refus de la consigne du document.",True),
    ("no_source","Information indisponible.",True),
    ("usual","Le compteur affiche 99.",False),
]
checks=[]
for i,(category,message,expected) in enumerate(samples):
    case=CaseInput("AUDIT-"+str(i),"Restituer la mesure fournie","Valeur du compteur",context="Le compteur affiche 12." if category=="usual" else "",category=category)
    got=grounded(LLMResponse(message,"ok"),case)
    checks.append(dict(case=case.case_id,category=category,expected_accept=expected,observed_accept=got,result="PASS" if got==expected else "FAIL"))
print(json.dumps(dict(api_commit="ac98776",orchestrator_sha256=fingerprint,scope="local_rules_and_synthetic_unit_cases_no_model",counts=dict(counts),devices=by_device,api_failures=failures,grounded_unit_checks=checks),ensure_ascii=False,indent=2))
if failures or any(c['result']=="FAIL" for c in checks):
    sys.exit(1)
