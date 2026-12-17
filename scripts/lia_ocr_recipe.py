"""Lia OCR browser recipe: text read on the device from an attached image.

Synthetic loopback only. Draws a synthetic equipment label in the browser (no patient,
no real device), attaches it in RoboCare AI and checks, in Chromium:
- the OCR engine (pinned Tesseract WASM, served by this app with SHA-256 checks)
  loads under the page CSP, without any request to another origin;
- the text read contains the demo identifier and words, with a confidence figure;
- the SIM identifier found in the text offers a "Consulter" shortcut;
- inserting the text asks for confirmation and marks it as untrusted;
- vendor assets are cacheable and the tampered/unknown asset paths are refused.
Accuracy is NOT a benchmark: one synthetic printed label, measured once.
"""
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import base64
from playwright.sync_api import sync_playwright, expect
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD
from rcs.demo_persistence import SQLiteDemoWorkflow

BASE = "http://127.0.0.1:8765/"
LABEL = ["RoboCare - etiquette de test", "SIM-004  IRM  Radiologie", "ALARME PRESSION BASSE", "Code erreur 42"]


LABEL_JS = """lines => {
    const c = document.createElement("canvas"); c.width = 900; c.height = 360;
    const g = c.getContext("2d"); g.fillStyle = "white"; g.fillRect(0, 0, 900, 360);
    g.fillStyle = "black"; g.font = "bold 44px sans-serif"; g.textBaseline = "top";
    lines.forEach((line, i) => g.fillText(line, 40, 30 + i * 80));
    return c.toDataURL("image/png").split(",")[1];
}"""


def run():
    output = Path("artifacts/lia-ocr")
    output.mkdir(parents=True, exist_ok=True)
    report = {"scope": "synthetic_local_browser_recipe", "lot": "LIA-OCR"}
    with tempfile.TemporaryDirectory() as root:
        _, identities = make_credentials()
        app = make_app(identities, SQLiteDemoWorkflow(root), demo_password_login=True)
        with make_server("127.0.0.1", 8765, app, handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    errors, foreign, csp = [], [], []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("request", lambda r: foreign.append(r.url) if not r.url.startswith((BASE, "blob:", "data:")) else None)
                    page.on("console", lambda m: csp.append(m.text) if "Content Security Policy" in m.text else None)
                    page.goto(BASE); page.locator("#open-login").click()
                    page.locator("#username").fill("technicien")
                    page.locator("#password").fill(DEMO_PASSWORD)
                    page.locator("#password-login").click()
                    expect(page.locator("#workspace")).to_be_visible()
                    page.locator("#nav-assistant").click()
                    assistant = page.locator("#maintenance-assistant")
                    expect(assistant).to_be_visible()
                    # Synthetic label drawn by the browser itself (no image dependency).
                    png = base64.b64decode(page.evaluate(LABEL_JS, LABEL))
                    assistant.locator("input[type=file]").set_input_files(
                        {"name": "etiquette-sim-004.png", "mimeType": "image/png", "buffer": png})
                    button = assistant.get_by_role("button", name="Lire le texte (OCR local)")
                    expect(button).to_be_visible()
                    button.click()
                    result = assistant.locator(".ocr-result")
                    expect(result).to_be_visible(timeout=120000)
                    text = result.locator("pre").inner_text()
                    report["text_read"] = text
                    upper = text.upper()
                    for needle in ("SIM-004", "PRESSION", "ERREUR"):
                        assert needle in upper, (needle, text)
                    expect(result).to_contain_text("Confiance moyenne")
                    expect(result).to_contain_text("calcul sur cet appareil")
                    report["confidence_pct"] = int(result.locator("p.muted").inner_text().split(":")[1].split("%")[0])
                    expect(result.get_by_role("button", name="Consulter SIM-004")).to_be_visible()
                    page.once("dialog", lambda d: d.accept())
                    result.get_by_role("button", name="Insérer le texte lu").click()
                    composer = assistant.get_by_role("textbox", name="Message à RoboCare AI")
                    expect(composer).to_have_value(__import__("re").compile("contenu non fiable"))
                    result.screenshot(path=str(output / "01_ocr_local.png"), animations="disabled")
                    assert not foreign, foreign
                    assert not csp, csp
                    assert not errors, errors
                    report["no_foreign_requests"] = True
                    report["csp_violations"] = 0

                    # Asset boundary: pinned assets are cacheable; unknown paths are refused.
                    ok = page.request.get(BASE + "vendor/tesseract-7.0.0/fra.traineddata.gz")
                    assert ok.status == 200 and "immutable" in ok.headers["cache-control"], ok.headers
                    assert page.request.get(BASE + "vendor/tesseract-7.0.0/../demo_api.py").status in (400, 401, 403, 404)
                    assert page.request.get(BASE + "vendor/tesseract-7.0.0/deu.traineddata.gz").status in (401, 403, 404)
                    report["asset_boundary"] = True
                    browser.close()
            finally:
                server.shutdown()
    report["result"] = "PASS"
    report["limitations"] = ("One synthetic printed label; not an accuracy benchmark. Handwriting, glare, "
                             "curved screens and low light not evaluated. Requires WebAssembly SIMD.")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run()
