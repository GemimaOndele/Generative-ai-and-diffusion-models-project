"""Exercise the application chat with verified local CPU weights on synthetic cases."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults

from rcs92_offline_model_smoke import MODELS, verified_weights

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Role
from rcs.demo_api import make_app, make_credentials


def run(label, folder):
    if os.getenv("HF_HUB_OFFLINE") != "1" or os.getenv("TRANSFORMERS_OFFLINE") != "1":
        raise RuntimeError("offline model flags required")
    spec = MODELS[label]
    verified_weights(folder, spec)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(2)
    torch.manual_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        folder, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        torch_dtype=torch.float32)
    model.eval()
    observed = {}
    question = {"A": "Quel est l'état du flux simulé ?", "B": "Que montre la tendance simulée ?"}[label]

    class CpuFixture(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send_json(self, status, payload):
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            if self.path != "/api/chat" or observed or not 1 <= length <= 8192:
                return self.send_json(403, {})
            payload = json.loads(self.rfile.read(length))
            messages = payload.get("messages", [])
            if (payload.get("model") != spec["id"] or len(messages) != 2 or
                    messages[0]["role"] != "system" or "SIM-001" not in messages[0]["content"] or
                    messages[-1] != {"role": "user", "content": question} or "tools" in payload):
                return self.send_json(403, {})
            rendered = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            data = tokenizer(rendered, return_tensors="pt", add_special_tokens=False)
            length = data["input_ids"].shape[-1]
            started = time.monotonic()
            with torch.inference_mode():
                generated = model.generate(**data, max_new_tokens=24, do_sample=False,
                                           pad_token_id=tokenizer.eos_token_id)[0, length:]
            text = tokenizer.decode(generated, skip_special_tokens=True).strip()
            observed.update(tokens=int(generated.numel()), inference_ms=round((time.monotonic() - started) * 1000, 1),
                            output_sha256=hashlib.sha256(text.encode()).hexdigest())
            self.send_json(200, {"done": True, "message": {"role": "assistant", "content": text}})

    tokens, identities = make_credentials()
    app = make_app(identities)
    request = json.dumps({"equipment_id": "SIM-001", "step": 7,
                          "question": question, "previous": []}).encode()

    def call(role):
        env = {}
        setup_testing_defaults(env)
        env.update(REQUEST_METHOD="POST", PATH_INFO="/api/assistant/chat", QUERY_STRING="",
                   HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", CONTENT_TYPE="application/json",
                   CONTENT_LENGTH=str(len(request)), HTTP_AUTHORIZATION="Bearer " + tokens[role.value])
        env["wsgi.input"] = io.BytesIO(request)
        statuses = []
        response = b"".join(app(env, lambda status, headers: statuses.append(int(status.split()[0]))))
        return statuses[0], json.loads(response)

    with ThreadingHTTPServer(("127.0.0.1", 11434), CpuFixture) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            settings = {"RCS_OLLAMA_ENABLED": "yes", **{
                f"RCS_OLLAMA_MODEL_{route}": model_spec["id"] for route, model_spec in MODELS.items()
            }}
            with patch.dict(os.environ, settings):
                denied, _ = call(Role.FINANCE)
                if denied != 403 or observed:
                    raise RuntimeError("role protection failed")
                status, result = call(Role.TECHNICIAN)
                if status != 200 or result.get("llm_status") != "generated" or result.get("llm_route") != label:
                    raise RuntimeError("chat generation failed")
                if not observed.get("tokens") or result.get("actions") != []:
                    raise RuntimeError("unexpected evidence")
        finally:
            server.shutdown()
            worker.join()
    return {"scope": "synthetic_chat_cpu_fixture_not_ollama_runtime", "route": label, "model": spec["id"],
            "revision": spec["revision"], "weights_sha256": spec["weights_sha256"],
            "http_application": status, "finance_denied": denied, "llm_ms": result["llm_latency_ms"],
            "recorded_text": False, "clinical_evaluation": False, **observed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=sorted(MODELS))
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    evidence = run(args.label, args.folder)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence))
