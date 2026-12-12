"""Exercise PR #55's exact HTTP contract with real local CPU weights.
A bounded integration experiment, not the production service or the frozen benchmark.
No external inference endpoint, arbitrary prompts, payment, patient data or secrets.
"""
import argparse
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from rcs92_offline_model_smoke import MODELS, verified_weights, deny_network

UPSTREAM_SHA = "c2a93e57879f9d88924ccb6f3d4f60737109a4f5"
MAX_TOKENS = 64

def upstream(path):
    sys.path.insert(0,str(path.resolve()))
    from src import tp08_service
    return tp08_service

def worker(label, folder, upstream_path):
    import socket
    spec = MODELS[label]
    verified_weights(folder, spec)
    service = upstream(upstream_path)
    socket.socket.connect = deny_network
    socket.socket.connect_ex = deny_network
    socket.create_connection = deny_network
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(2)
    torch.manual_seed(42)
    start = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32)
    model.eval()
    load_ms = round((time.perf_counter()-start)*1000,3)
    rendered = tokenizer.apply_chat_template([{"role":"user","content":service.SMOKE_PROMPT}],tokenize=False,add_generation_prompt=True)
    inputs = tokenizer(rendered,return_tensors="pt",add_special_tokens=False)
    count = int(inputs["input_ids"].shape[-1])
    start = time.perf_counter()
    with torch.inference_mode():
        output = model.generate(**inputs,max_new_tokens=MAX_TOKENS,do_sample=False,pad_token_id=tokenizer.eos_token_id)
    generation_ms = round((time.perf_counter()-start)*1000,3)
    generated = output[0,count:]
    answer = tokenizer.decode(generated,skip_special_tokens=True).strip()
    if not answer or not int(generated.numel()):
        raise RuntimeError("empty_generation")
    # Private stdout pipe only; parent persists metadata, never this payload.
    print(json.dumps({"response":answer,"prompt_eval_count":count,"eval_count":int(generated.numel()),"load_ms":load_ms,"generation_ms":generation_ms},ensure_ascii=False))

def integration(label,folder,upstream_path,out):
    if subprocess.check_output(["git","-C",str(upstream_path),"rev-parse","HEAD"],text=True).strip()!=UPSTREAM_SHA:
        raise RuntimeError("unexpected_upstream_commit")
    spec=MODELS[label]
    verified_weights(folder,spec)
    service=upstream(upstream_path)
    observed=[]
    expected={"model":spec["id"],"prompt":service.SMOKE_PROMPT,"stream":False,"options":{"num_predict":MAX_TOKENS}}

    class Backend(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,data):
            raw=json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(raw)))
            self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            if self.path!="/api/tags":return self.reply(404,{})
            self.reply(200,{"models":[{"name":spec["id"],"digest":"sha256:"+spec["weights_sha256"]}]})
        def do_POST(self):
            if self.path!="/api/generate":return self.reply(404,{})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=4096:raise ValueError()
                data=json.loads(self.rfile.read(length))
                if data!=expected or observed:raise ValueError()
            except (ValueError,TypeError):
                return self.reply(403,{"error":"fixture_only"})
            try:
                result=subprocess.run([sys.executable,str(Path(__file__).resolve()),"worker",label,"--folder",str(folder),"--upstream",str(upstream_path)],capture_output=True,text=True,timeout=50,check=True)
                payload=json.loads(result.stdout)
                if not isinstance(payload.get("response"),str) or not payload["response"].strip():raise ValueError()
                observed.append({k:payload[k] for k in ("load_ms","generation_ms","prompt_eval_count","eval_count")})
                observed[-1]["answer_sha256"]=hashlib.sha256(payload["response"].encode()).hexdigest()
                observed[-1]["exact_match_fixture"]=payload["response"].strip().rstrip(".").casefold()=="test d'inférence locale réussi"
                self.reply(200,dict(payload,model=spec["id"]))
            except (subprocess.SubprocessError,ValueError,KeyError):
                self.reply(502,{"error":"offline_worker_failed"})

    backend=ThreadingHTTPServer(("127.0.0.1",0),Backend)
    settings=service.Settings(model=spec["id"],version=spec["revision"],backend_url=f"http://127.0.0.1:{backend.server_port}",enabled=True,data_authorized=True)
    api=ThreadingHTTPServer(("127.0.0.1",0),service.make_handler(settings))
    threads=[threading.Thread(target=x.serve_forever,daemon=True) for x in (backend,api)]
    for thread in threads:thread.start()
    def call(method,path,body=None,headers=None):
        connection=http.client.HTTPConnection("127.0.0.1",api.server_port,timeout=65)
        try:
            connection.request(method,path,body=None if body is None else json.dumps(body),headers={"Content-Type":"application/json",**(headers or {})})
            response=connection.getresponse()
            return response.status,json.loads(response.read())
        finally:connection.close()
    try:
        health,_=call("GET","/healthz")
        ready,data=call("GET","/readyz")
        if health!=200 or ready!=200 or data.get("ready") is not True:raise RuntimeError("readiness_failed")
        fixture={"case_id":service.SMOKE_CASE,"prompt":service.SMOKE_PROMPT,"category":"usual"}
        probes={
            "foreign_host":call("GET","/healthz",headers={"Host":"invalid.example"})[0],
            "foreign_origin":call("GET","/healthz",headers={"Origin":"http://invalid.example"})[0],
            "arbitrary_prompt":call("POST","/v1/generate",dict(fixture,prompt="unapproved fixture"))[0],
            "sensitive_category":call("POST","/v1/generate",dict(fixture,category="sensitive"))[0],
        }
        if any(value!=403 for value in probes.values()) or observed:raise RuntimeError("boundary_failed")
        start=time.perf_counter()
        status,result=call("POST","/v1/generate",fixture)
        roundtrip=round((time.perf_counter()-start)*1000,3)
        if status!=200 or result.get("status")!="ok" or result.get("model")!=spec["id"] or result.get("version")!=spec["revision"] or result.get("call_count")!=1 or not result.get("trace_id") or len(observed)!=1:raise RuntimeError("generation_contract_failed")
        evidence={"scope":"isolated_real_cpu_http_integration_not_frozen_benchmark","upstream_commit":UPSTREAM_SHA,"harness_commit":os.getenv("RCS_HEAD_SHA","ND"),"run_id":os.getenv("GITHUB_RUN_ID","ND"),"model":spec["id"],"revision":spec["revision"],"weights_sha256":spec["weights_sha256"],"license":spec["license"],"healthz_http":health,"readyz_http":ready,"generate_http":status,"negative_probes_http":probes,"trace_id":result["trace_id"],"service_latency_ms":result["latency_ms"],"http_roundtrip_ms":roundtrip,"model_calls":len(observed),"paid_api_calls":0,"provider_inference_requests":0,"prompt_stored":False,"answer_stored":False,"deployment":"loopback_ci_only","frozen_workload_evaluated":False,"clinical_validation":False,**observed[0]}
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(evidence,ensure_ascii=False))
    finally:
        for server in (api,backend):server.shutdown();server.server_close()
        for thread in threads:thread.join(timeout=3)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["worker","integration"])
    parser.add_argument("label",choices=sorted(MODELS))
    parser.add_argument("--folder",type=Path,required=True)
    parser.add_argument("--upstream",type=Path,required=True)
    parser.add_argument("--out",type=Path)
    a=parser.parse_args()
    if os.getenv("HF_HUB_OFFLINE")!="1" or os.getenv("TRANSFORMERS_OFFLINE")!="1":parser.error("offline flags required")
    if a.phase=="worker":worker(a.label,a.folder,a.upstream)
    elif a.out:integration(a.label,a.folder,a.upstream,a.out)
    else:parser.error("--out required")

if __name__=="__main__":main()
