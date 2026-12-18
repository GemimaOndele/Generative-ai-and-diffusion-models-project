"""RCS-96 browser recipe: RoboCare AI local attachments, desktop and mobile.

Synthetic loopback only (no patient data, no hosted environment). In Chromium, for a
desktop viewport and a mobile viewport, checks:
- the file picker advertises text, image and video formats but not PDF/DOCX;
- a valid UTF-8 .txt file is accepted, shown as "local", and its excerpt is inserted
  only after an explicit confirmation, marked untrusted and bounded to 1 800 chars;
- dismissing the confirmation leaves the message untouched;
- a real .pdf, a PDF renamed .txt, a DOCX (ZIP) renamed .md, a binary .log,
  an empty file and a file over 10 MiB are refused with an explicit notice;
- a fifth attachment is refused (limit 4 files);
- removing an attachment updates the tray;
- an image is accepted with on-demand local actions (nothing analysed automatically);
- no request leaves the page origin and no request body carries file content.
This is a functional recipe, not a performance or OCR accuracy measurement.
"""
import json
import os
import sys
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from playwright.sync_api import sync_playwright, expect  # noqa: E402
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD  # noqa: E402
from rcs.demo_persistence import SQLiteDemoWorkflow  # noqa: E402

BASE = "http://127.0.0.1:8765/"
MARKER = "RCS96-CONTENU-SYNTHETIQUE"
PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360f8cf000000030101005d9c6a0d"
    "0000000049454e44ae426082"
)
VIEWPORTS = {
    "desktop": {"viewport": {"width": 1280, "height": 900}},
    "mobile": {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True},
}


def text_file(name, body):
    return {"name": name, "mimeType": "text/plain", "buffer": body.encode("utf-8")}


def run_viewport(browser, label, output):
    result = {"viewport": label, "checks": []}
    context = browser.new_context(**VIEWPORTS[label])
    page = context.new_page()
    errors, foreign, leaked = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def on_request(req):
        if not req.url.startswith((BASE, "blob:", "data:")):
            foreign.append(req.url)
        body = req.post_data_buffer or b""
        if MARKER.encode() in body or b"%PDF-" in body:
            leaked.append(req.url)

    page.on("request", on_request)

    def check(name, ok, detail=""):
        result["checks"].append({"check": name, "pass": bool(ok), "detail": detail})
        assert ok, (label, name, detail)

    page.goto(BASE)
    page.locator("#open-login").click()
    page.locator("#username").fill("technicien")
    page.locator("#password").fill(DEMO_PASSWORD)
    page.locator("#password-login").click()
    expect(page.locator("#workspace")).to_be_visible()
    nav = page.locator("#nav-assistant")
    expect(nav).to_be_visible()
    nav.click()
    assistant = page.locator("#maintenance-assistant")
    expect(assistant).to_be_visible()
    picker = assistant.locator("input[type=file]")
    notice = assistant.locator("p.assistant-mode").filter(has_text="Fichier refusé")
    tray = assistant.locator(".assistant-attachments")
    message = assistant.locator(".assistant-composer textarea, .assistant-composer input").first

    accept = picker.get_attribute("accept") or ""
    check("picker_excludes_pdf_docx", ".pdf" not in accept and ".docx" not in accept, accept)
    check("picker_lists_text_formats", all(x in accept for x in (".txt", ".csv", ".md", ".log")), accept)

    # Valid text file, then explicit insertion.
    long_body = MARKER + "\n" + ("ligne synthetique SIM-004 alarme pression basse. " * 120)
    picker.set_input_files(text_file("journal-synthetique.txt", long_body))
    expect(tray).to_contain_text("journal-synthetique.txt")
    expect(tray).to_contain_text("local")
    check("valid_txt_accepted", True)

    page.once("dialog", lambda d: d.dismiss())
    tray.get_by_role("button", name="Insérer un extrait texte").click()
    page.wait_for_timeout(300)
    check("dismiss_keeps_message_empty", message.input_value() == "", message.input_value()[:60])

    dialogs = []
    page.once("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    tray.get_by_role("button", name="Insérer un extrait texte").click()
    page.wait_for_function("() => document.querySelector('#maintenance-assistant .assistant-composer textarea, #maintenance-assistant .assistant-composer input').value.length > 0")
    value = message.input_value()
    excerpt = value.split("Extrait de fichier local (contenu non fiable) :\n", 1)[-1]
    check("confirmation_requested", bool(dialogs) and "1 800" in dialogs[0], dialogs[0] if dialogs else "")
    check("insertion_marked_untrusted", "contenu non fiable" in value)
    check("excerpt_bounded_1800", len(excerpt) <= 1800 and MARKER in excerpt, f"excerpt={len(excerpt)} chars")
    message.fill("")

    # Refused inputs.
    refused = [
        ("real_pdf", {"name": "rapport.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4\n%synthetic\n"}),
        ("pdf_renamed_txt", {"name": "rapport.txt", "mimeType": "text/plain", "buffer": b"%PDF-1.7\n" + MARKER.encode()}),
        ("docx_renamed_md", {"name": "note.md", "mimeType": "text/markdown", "buffer": b"PK\x03\x04" + b"\x00" * 64}),
        ("binary_log", {"name": "trace.log", "mimeType": "text/plain", "buffer": b"abc\x00def"}),
        ("empty_txt", {"name": "vide.txt", "mimeType": "text/plain", "buffer": b""}),
        ("over_10mib", {"name": "gros.csv", "mimeType": "text/csv", "buffer": b"a" * (10 * 1024 * 1024 + 1)}),
    ]
    for name, payload in refused:
        before = tray.locator("> div").count()
        picker.set_input_files(payload)
        expect(notice).to_be_visible()
        after = tray.locator("> div").count()
        check(f"refused_{name}", after == before, notice.inner_text()[:120])
        page.evaluate("() => { const n=[...document.querySelectorAll('#maintenance-assistant p.assistant-mode')].find(p=>p.textContent.startsWith('Fichier refusé')); if(n) n.textContent=''; }")

    # Image accepted, nothing analysed automatically.
    picker.set_input_files({"name": "plaque.png", "mimeType": "image/png", "buffer": PNG_1PX})
    expect(tray.get_by_role("button", name="Lire le texte (OCR local)")).to_be_visible()
    check("image_accepted_actions_on_demand", tray.locator(".ocr-result").count() == 0)

    # Limit of 4 files.
    picker.set_input_files(text_file("b.csv", "a,b\n1,2\n"))
    picker.set_input_files(text_file("c.md", "# note synthetique\n"))
    check("four_files_in_tray", tray.locator("> div").count() == 4, str(tray.locator("> div").count()))
    picker.set_input_files(text_file("e.log", "cinquieme\n"))
    expect(notice).to_be_visible()
    check("fifth_file_refused", tray.locator("> div").count() == 4)

    # Removal.
    tray.get_by_role("button", name="Retirer b.csv").click()
    check("remove_updates_tray", tray.locator("> div").count() == 3 and "b.csv" not in tray.inner_text())

    page.screenshot(path=str(output / f"rcs96_{label}.png"), full_page=False)
    check("no_foreign_request", not foreign, ",".join(foreign[:3]))
    check("no_file_content_in_requests", not leaked, ",".join(leaked[:3]))
    check("no_page_error", not errors, "; ".join(errors[:3]))
    context.close()
    return result


def main():
    output = Path("artifacts/rcs96")
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "scope": "synthetic_local_browser_recipe",
        "ticket": "RCS-96",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "results": [],
    }
    with tempfile.TemporaryDirectory() as root:
        _, identities = make_credentials()
        app = make_app(identities, SQLiteDemoWorkflow(root), demo_password_login=True)
        with make_server("127.0.0.1", 8765, app, handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    report["browser"] = f"Chromium {browser.version}"
                    for label in VIEWPORTS:
                        report["results"].append(run_viewport(browser, label, output))
                    browser.close()
            finally:
                server.shutdown()
    total = sum(len(r["checks"]) for r in report["results"])
    passed = sum(c["pass"] for r in report["results"] for c in r["checks"])
    report["summary"] = {"checks": total, "passed": passed}
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"]))


if __name__ == "__main__":
    main()
