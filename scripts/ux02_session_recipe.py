"""UX-02 browser recipe: sign-in feedback, password visibility and session expiry.

Synthetic loopback only. Checks, in Chromium:
- a wrong password shows an inline alert, marks the field invalid and keeps focus on it;
- the password visibility toggle is a labelled toggle button (aria-pressed);
- two minutes before expiry a warning offers "Rester connecté"; renewing hides it;
- client-side expiry and a server-side revocation both return to the sign-in page
  with an explicit message (no silent failure, no stale workspace);
- English labels; axe-core (no serious/critical violation) on the sign-in page and
  with the expiry warning displayed; no horizontal overflow at 360 px.
Not a substitute for an independent human review.
"""
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from playwright.sync_api import sync_playwright, expect
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD
from rcs.demo_persistence import SQLiteDemoWorkflow
from ux01_dashboard_dossier_recipe import axe_source, axe_audit, no_horizontal_overflow

BASE = "http://127.0.0.1:8765/"


def sign_in(page, username="responsable", password=DEMO_PASSWORD):
    page.locator("#username").fill(username)
    page.locator("#password").fill(password)
    page.locator("#password-login").click()


def run():
    output = Path("artifacts/ux02")
    output.mkdir(parents=True, exist_ok=True)
    report = {"scope": "synthetic_local_browser_recipe", "lot": "UX-02"}
    with tempfile.TemporaryDirectory() as root:
        _, identities = make_credentials()
        app = make_app(identities, SQLiteDemoWorkflow(root), demo_password_login=True)
        with make_server("127.0.0.1", 8765, app, handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    axe = axe_source()
                    errors = []
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(BASE); page.locator("#open-login").click()

                    # Wrong password: inline alert, invalid field, focus kept on it.
                    sign_in(page, password="mauvais-mot-de-passe")
                    alert = page.locator("#login-alert")
                    expect(alert).to_have_text("Identifiant ou mot de passe incorrect.")
                    expect(page.locator("#password")).to_have_attribute("aria-invalid", "true")
                    expect(page.locator("#password")).to_be_focused()
                    expect(page.locator("#password")).to_have_value("")
                    expect(page.locator("#workspace")).to_be_hidden()
                    report["wrong_password_feedback"] = True

                    toggle = page.locator("#password-form .password-toggle")
                    expect(toggle).to_have_attribute("aria-pressed", "false")
                    page.locator("#password").fill("visible-check")
                    toggle.click()
                    expect(page.locator("#password")).to_have_attribute("type", "text")
                    expect(toggle).to_have_attribute("aria-pressed", "true")
                    toggle.click()
                    expect(page.locator("#password")).to_have_attribute("type", "password")
                    report["password_toggle"] = True
                    page.locator("#session-panel").screenshot(path=str(output / "01_connexion_erreur.png"),
                                                              animations="disabled")
                    blocking, other = axe_audit(page, axe)
                    report["axe_sign_in"] = blocking
                    report["axe_sign_in_minor"] = other
                    assert not blocking, blocking

                    # Successful sign-in clears the alert.
                    sign_in(page)
                    expect(page.locator("#workspace")).to_be_visible()
                    expect(alert).to_be_hidden()

                    # Expiry warning two minutes before the end, then renewal.
                    page.evaluate("sessionDeadline = Date.now() + 90000")
                    warning = page.locator("#session-expiry")
                    expect(warning).to_be_visible()
                    expect(warning.get_by_role("alert")).to_contain_text("Votre session expire bientôt")
                    page.screenshot(path=str(output / "02_avertissement_expiration.png"), animations="disabled")
                    blocking, _ = axe_audit(page, axe)
                    report["axe_expiry_warning"] = blocking
                    assert not blocking, blocking
                    warning.get_by_role("button", name="Rester connecté").click()
                    expect(warning).to_be_hidden()
                    expect(page.locator("#status")).to_have_text("Session prolongée.")
                    remaining = page.evaluate("sessionDeadline - Date.now()")
                    assert remaining > 1700_000, remaining
                    report["renewal"] = True

                    # Client-side expiry: back to sign-in with an explicit message.
                    page.evaluate("sessionDeadline = Date.now() - 1")
                    expect(page.locator("#workspace")).to_be_hidden()
                    expect(alert).to_contain_text("Votre session a expiré")
                    expect(page.locator("#username")).to_be_focused()
                    report["client_expiry"] = True

                    # Server-side revocation (e.g. expiry on another tab): the next
                    # call answers 401 and the UI returns to sign-in.
                    sign_in(page)
                    expect(page.locator("#workspace")).to_be_visible()
                    page.evaluate("fetch('/api/session', {method: 'DELETE', headers: {Authorization: 'Bearer ' + token}})")
                    # Next authenticated call (background refresh or user action).
                    page.evaluate("request('/api/dashboard').catch(() => null)")
                    expect(page.locator("#workspace")).to_be_hidden()
                    expect(alert).to_contain_text("Votre session a expiré")
                    report["server_expiry"] = True

                    # English labels.
                    page.evaluate("applyLocale('en-US')")
                    expect(page.locator("#password-form .password-toggle")).to_have_text("Show")
                    sign_in(page, password="wrong-password-x")
                    expect(alert).to_have_text("Incorrect username or password.")
                    page.evaluate("applyLocale('fr-FR')")
                    report["english_labels"] = True

                    mobile = browser.new_page(viewport={"width": 360, "height": 780})
                    mobile.on("pageerror", lambda e: errors.append(str(e)))
                    mobile.goto(BASE); mobile.locator("#open-login").click()
                    sign_in(mobile, password="mauvais-mot-de-passe")
                    expect(mobile.locator("#login-alert")).to_be_visible()
                    assert no_horizontal_overflow(mobile)
                    mobile.screenshot(path=str(output / "03_connexion_mobile.png"), full_page=True,
                                      animations="disabled")
                    sign_in(mobile)
                    expect(mobile.locator("#workspace")).to_be_visible()
                    mobile.evaluate("sessionDeadline = Date.now() + 60000")
                    expect(mobile.locator("#session-expiry")).to_be_visible()
                    assert no_horizontal_overflow(mobile)
                    report["responsive_360"] = True
                    assert not errors, errors
                    browser.close()
            finally:
                server.shutdown()
    report["result"] = "PASS"
    report["limitations"] = "Automated recipe on synthetic data; timers driven by the page clock; no human UX validation."
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run()
