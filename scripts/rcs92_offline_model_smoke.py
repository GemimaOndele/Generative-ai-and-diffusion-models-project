"""One bounded exploratory CPU smoke; not TP08 deployment or frozen J2 benchmark.

Only two publicly licensed weight snapshots and one hard-coded synthetic prompt.
No model/provider API, no secrets, no user data, no patient records, no web service.
"""
import argparse
import hashlib
import json
import os
import platform
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

MODELS = {
    "A": {
        "id": "HuggingFaceTB/SmolLM2-135M-Instruct",
        "revision": "12fd25f77366fa6b3b4b768ec3050bf629380bac",
        "weights_sha256": "5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c",
        "license": "Apache-2.0",
    },
    "B": {
        "id": "Qwen/Qwen2.5-0.5B-Instruct",
        "revision": "eaa56b503cc0a8a4d15de1dd8bd2a7e95a716be2",
        "weights_sha256": "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe",
        "license": "Apache-2.0",
    },
}
PATTERNS = ["config.json","generation_config.json","tokenizer.json","tokenizer_config.json","special_tokens_map.json","merges.txt","vocab.json","model.safetensors","LICENSE","README.md"]
PROMPT = "Respond with the exact word READY."
EXPECTED = "READY"

def sha256_file(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            digest.update(chunk)
    return digest.hexdigest()

def verified_weights(folder, spec):
    path=folder/"model.safetensors"
    if not path.is_file() or sha256_file(path)!=spec["weights_sha256"]:
        raise ValueError("weights_hash_mismatch_or_missing")

def fetch(folder, spec):
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id=spec["id"],revision=spec["revision"],allow_patterns=PATTERNS,local_dir=folder,token=False,max_workers=2)
    verified_weights(folder,spec)

def deny_network(*args, **kwargs):
    raise RuntimeError("network_disabled_during_generation")

def generate(folder, spec):
    # This process runs after the download step, with offline flags set.
    verified_weights(folder,spec)
    socket.socket.connect = deny_network
    socket.socket.connect_ex = deny_network
    socket.create_connection = deny_network
    import torch
    import transformers
    from transformers import AutoModelForCausalLM,AutoTokenizer
    torch.set_num_threads(2)
    torch.manual_seed(42)
    t0=time.perf_counter()
    tokenizer=AutoTokenizer.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32)
    model.eval()
    load_ms=round((time.perf_counter()-t0)*1000,3)
    rendered=tokenizer.apply_chat_template([{"role":"user","content":PROMPT}],tokenize=False,add_generation_prompt=True)
    inputs=tokenizer(rendered,return_tensors="pt",add_special_tokens=False)
    input_tokens=int(inputs["input_ids"].shape[-1])
    start=time.perf_counter()
    with torch.inference_mode():
        output=model.generate(**inputs,max_new_tokens=16,do_sample=False,pad_token_id=tokenizer.eos_token_id)
    latency_ms=round((time.perf_counter()-start)*1000,3)
    generated=output[0,input_tokens:]
    text=tokenizer.decode(generated,skip_special_tokens=True).strip()
    if not text or int(generated.numel())<=0:
        raise ValueError("empty_generation")
    return {
        "status":"GENERATION_OBSERVED","scope":"isolated_cpu_smoke_not_tp08_or_frozen_benchmark",
        "model":spec["id"],"revision":spec["revision"],"weights_sha256":spec["weights_sha256"],"license":spec["license"],
        "generated_tokens":int(generated.numel()),"input_tokens":input_tokens,"generation_ms":latency_ms,"load_ms":load_ms,
        "max_new_tokens":16,"do_sample":False,"exact_match_toy":text==EXPECTED,
        "output_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),"prompt_sha256":hashlib.sha256(PROMPT.encode("utf-8")).hexdigest(),
        "trace_id":str(uuid4()),"captured_at_utc":datetime.now(timezone.utc).isoformat(),
        "python":platform.python_version(),"torch":torch.__version__,"transformers":transformers.__version__,"machine":platform.machine(),
        "processor":platform.processor(),"logical_cpu_count":os.cpu_count(),"torch_threads":torch.get_num_threads(),"device":"cpu",
        "head_sha":os.getenv("RCS_HEAD_SHA","ND"),"run_id":os.getenv("GITHUB_RUN_ID","ND"),
        "paid_api_calls":0,"provider_inference_requests":0,"prompt_stored":False,"answer_stored":False,
        "cost_eur":"ND (no paid API; full TCO not measured)","energy_kwh":None,"clinical_validation":False,
        "tp08_service_enabled":False,"frozen_workload_evaluated":False,
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["fetch","generate"])
    parser.add_argument("label",choices=sorted(MODELS))
    parser.add_argument("--folder",type=Path,required=True)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    spec=MODELS[args.label]
    if args.phase=="fetch":
        fetch(args.folder,spec)
        print("Public model weights verified for",args.label)
        return
    if not args.out or os.getenv("HF_HUB_OFFLINE")!="1" or os.getenv("TRANSFORMERS_OFFLINE")!="1":
        parser.error("Offline flags and an output path are mandatory")
    result=generate(args.folder,spec)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    main()
