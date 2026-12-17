"""Real generation on two hash-pinned GGUF models, one process at a time."""
import json
import os
from pathlib import Path
import sys
import tempfile
from time import monotonic,sleep
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.hosted_assistant import HostedAssistant,MODEL,SECONDARY_MODEL
from rcs_hosted_chat_recipe import request
from rcs.demo_api import make_app,make_credentials
from rcs.access_policy import Role

def main():
    os.environ["RCS_HOSTED_SECONDARY"]="yes"
    with tempfile.TemporaryDirectory() as tmp:
        engine=HostedAssistant(Path(tmp)/"models")
        try:
            engine.start()
            deadline=monotonic()+360
            while monotonic()<deadline and engine.secondary_state not in ("ready","unavailable"):
                if engine.readiness()=="unavailable":
                    break
                sleep(.5)
            while engine._busy and monotonic()<deadline:
                sleep(.5)
            assert engine.readiness()=="ready" and engine.secondary_state=="ready"
            tokens,identities=make_credentials()
            app=make_app(identities,hosted_assistant=engine)
            token=tokens[Role.CLINICAL.value]
            results=[]
            for language,question,expected in [("en","What is RoboCare AI?",SECONDARY_MODEL),("fr","Comment puis-je utiliser RoboCare ?",MODEL)]:
                old=engine.process
                code,job=request(app,"/api/assistant/chat",token,{"equipment_id":None,"step":None,"previous":[],"language":language,"question":question})
                assert code==200 and job["llm_status"]=="pending",job
                deadline=monotonic()+85
                while monotonic()<deadline:
                    code,answer=request(app,"/api/assistant/jobs/"+job["job_id"],token)
                    assert code==200
                    if answer["llm_status"]!="pending":
                        break
                    sleep(.25)
                assert answer["llm_status"]=="generated" and answer["llm_model"]==expected and answer["text"].strip(),answer
                assert old.poll() is not None and engine.process.poll() is None
                assert answer["actions"]==[]
                results.append({"model":expected,"latency_ms":answer["llm_latency_ms"],"previous_process_stopped":True})
            print(json.dumps({"scope":"synthetic_serial_two_model_generation","results":results,"concurrent_inference":False,"clinical_validation":False}))
        finally:
            engine.close()

if __name__=="__main__":
    main()
