"""Exercise the real CPU model through the app queue with synthetic accounts."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from time import monotonic, sleep
from wsgiref.util import setup_testing_defaults

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Role
from rcs.demo_api import make_app, make_credentials
from rcs.hosted_assistant import HostedAssistant, MODEL, WEIGHTS


def request(app, path, token, body=None):
    env = {}
    setup_testing_defaults(env)
    env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1")
    if token:
        env["HTTP_AUTHORIZATION"] = "Bearer " + token
    if body is not None:
        payload = json.dumps(body).encode()
        env.update(REQUEST_METHOD="POST", CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(payload)))
        env["wsgi.input"] = io.BytesIO(payload)
    status = []
    response = app(env, lambda code, headers: status.append(int(code.split()[0])))
    return status[0], json.loads(b"".join(response))


def verify(engine):
    tokens, identities = make_credentials()
    app = make_app(identities, hosted_assistant=engine)
    route = "/api/assistant/chat"
    clinician = tokens[Role.CLINICAL.value]
    body = {"equipment_id": None, "step": None, "previous": [], "language": "fr",
            "question": "Bonjour, je suis médecin. Comment puis-je utiliser RoboCare ?"}
    assert request(app, route, None, body)[0] == 401
    result = []
    for followup in (None, "Peux-tu ouvrir mes dossiers ?", "Could you briefly introduce RoboCare AI?"):
        if followup:
            body = {**body, "previous": [{"question": body["question"], "reply": answer["text"]}],
                    "question": followup}
        voice=followup=="Could you briefly introduce RoboCare AI?"
        if voice:
            body={**body,"language":"en","voice":True,"previous":[]}
        code, submitted = request(app, route, clinician, body)
        assert code == 200 and submitted["llm_status"] == "pending", submitted
        job = "/api/assistant/jobs/" + submitted["job_id"]
        assert request(app, job, tokens[Role.ADMIN.value])[0] == 404
        deadline = monotonic() + 57
        while monotonic() < deadline:
            code, answer = request(app, job, clinician)
            assert code == 200
            if answer["llm_status"] != "pending":
                break
            sleep(0.35)
        assert answer["llm_status"] == "generated" and answer["text"].strip(), answer
        assert answer["actions"] == []
        feedback = {"receipt": answer["feedback_receipt"], "rating": "helpful"}
        assert request(app, "/api/assistant/feedback", clinician, feedback)[0] == 201
        assert request(app, "/api/assistant/feedback", clinician, feedback)[0] == 404
        if followup=="Peux-tu ouvrir mes dossiers ?":
            assert answer["workspace_action"] == "open_cases"
        result.append({"generated": True, "voice": voice, "latency_ms": answer["llm_latency_ms"],
                       "answer_sha256": hashlib.sha256(answer["text"].encode()).hexdigest()})
    return {"scope": "synthetic_fixture_on_cpu", "model": MODEL, "results": result,
            "account_scope_verified": True, "proposal": "open_cases", "mutation": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--port", default=11435, type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if bool(args.binary) != bool(args.weights):
        parser.error("--binary and --weights must be provided together")
    with tempfile.TemporaryDirectory(prefix="rcs-inference-") as temporary:
        engine = HostedAssistant(Path(temporary) / "assistant", args.port)
        try:
            if args.binary:
                with args.weights.open("rb") as file:
                    assert hashlib.file_digest(file, "sha256").hexdigest() == WEIGHTS[2]
                engine.launch(args.binary.resolve(), args.weights.resolve())
                for _ in range(60):
                    try:
                        engine.generate([{"role": "user", "content": "Bonjour."}], max_tokens=8)
                        engine.state = "ready"
                        break
                    except (OSError, ValueError):
                        sleep(0.5)
            else:
                engine.start()
                deadline = monotonic() + 240
                while engine.readiness() == "starting" and monotonic() < deadline:
                    sleep(1)
            assert engine.readiness() == "ready", "CPU model failed its readiness generation"
            result = verify(engine)
            output = json.dumps(result, indent=2)
            if args.out:
                args.out.write_text(output + "\n", encoding="utf-8")
            print(output)
        finally:
            engine.close()


if __name__ == "__main__":
    main()
