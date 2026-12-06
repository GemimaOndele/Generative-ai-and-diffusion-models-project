"""Optional local Multi-LLM explanations for authorized synthetic replays."""
import json
import os
import time
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .maintenance_assistant import QUESTIONS


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def explain(result, question):
    """Send only curated questions and synthetic context to local Ollama."""
    if result["abstention"] or os.getenv("RCS_OLLAMA_ENABLED") != "yes":
        return result
    model_a = os.getenv("RCS_OLLAMA_MODEL_A")
    model_b = os.getenv("RCS_OLLAMA_MODEL_B")
    if not model_a or not model_b or model_a == model_b:
        return result
    route = "B" if question in QUESTIONS[1:3] else "A"
    model = model_b if route == "B" else model_a
    prompt = (
        "Reformule en francais le constat de cette simulation en deux phrases maximum. "
        "Conserve les limites et les valeurs ND. N'ajoute ni chiffres, ni diagnostic, "
        "ni instruction de maintenance.\n"
        f"Question: {question}\nConstat calcule: {result['text']}"
    )
    request = Request("http://127.0.0.1:11434/api/generate", method="POST",
                      headers={"Content-Type": "application/json"},
                      data=json.dumps({"model": model, "prompt": prompt, "stream": False,
                                       "options": {"num_predict": 96, "temperature": 0}}).encode())
    started = time.monotonic()
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=5) as response:
            payload = json.loads(response.read(16385))
        summary = payload["response"]
        if payload.get("done") is not True or not isinstance(summary, str) or not summary.strip() or len(summary) > 800:
            return dict(result, llm_status="unavailable")
    except (OSError, URLError, ValueError, KeyError, TypeError, AttributeError):
        return dict(result, llm_status="unavailable")
    return dict(result, llm_status="generated", llm_explanation=summary.strip(), llm_model=model,
                llm_route=route, llm_latency_ms=round((time.monotonic() - started) * 1000, 1))

