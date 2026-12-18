"""Read-only remote browser acceptance for the nine reserved demo accounts."""
import argparse
import getpass
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from time import monotonic
from hashlib import sha256
from playwright.sync_api import sync_playwright, expect

TARGETS = {
    "azure": "https://robocare-sentinel.redcoast-3909ee01.francecentral.azurecontainerapps.io",
    "render": "https://robotcare-sentinel.onrender.com",
}
ROLES = {"it_admin":"admin","biomedical_manager":"responsable",
         "biomedical_technician":"technicien","clinical_staff":"medecin",
         "operator":"manipulateur","midwife":"sage-femme","finance":"finance",
         "procurement":"achats","supplier":"fournisseur"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--password-file", type=Path, help="Local JSON mapping of demo usernames to passwords")
    parser.add_argument("--role", choices=ROLES, help="Run only one role for diagnosis")
    args = parser.parse_args()
    url = TARGETS[args.target]
    raw = args.password_file.read_text(encoding="utf-8-sig") if args.password_file else os.environ.get("RCS_PREVIEW_PASSWORDS_JSON")
    if raw:
        try:
            passwords = json.loads(raw)
        except json.JSONDecodeError:
            parser.error("RCS_PREVIEW_PASSWORDS_JSON is invalid JSON; unset it to enter passwords individually")
    else:
        passwords = {}
        for username in ROLES.values():
            while True:
                password = getpass.getpass(f"Password for {username} (hidden): ")
                if password:
                    passwords[username] = password
                    break
                print("Empty password; please try again.")
    if not isinstance(passwords, dict) or any(not isinstance(passwords.get(u), str) or not passwords[u] for u in ROLES.values()):
        parser.error("Nine demo account passwords required")
    selected = {args.role: ROLES[args.role]} if args.role else ROLES
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for role, username in selected.items():
                started = monotonic()
                context = browser.new_context(viewport={"width":1440,"height":900})
                stage = "anonymous"
                login_statuses = []
                try:
                    page = context.new_page()
                    page.set_default_timeout(30000)
                    page.goto(url + "/connexion", timeout=120000)
                    if not page.url.startswith(url + "/"):
                        raise RuntimeError("unexpected origin")
                    stage = "anonymous_api"
                    anonymous_status = page.request.get(url+"/api/accounts", timeout=120000).status
                    if anonymous_status != 401:
                        rows.append({"role":role,"passed":False,"stage":stage,"http_status":anonymous_status,"duration_ms":round((monotonic()-started)*1000)})
                        continue
                    stage = "login"
                    page.locator("#username").fill(username)
                    page.locator("#password").fill(passwords[username])
                    page.on("response", lambda response: login_statuses.append(response.status) if response.request.method == "POST" and response.url.startswith(url + "/") else None)
                    page.locator("#password-login").click()
                    expect(page.locator("body")).to_have_attribute("data-role", role, timeout=30000)
                    stage = "dashboard"
                    expect(page.locator("#role-dashboard")).to_be_visible()
                    expect(page.locator("#dashboard-views")).to_be_visible()
                    assert page.locator("#role-kpis > article").count() >= 2
                    stage = "mobile"
                    page.set_viewport_size({"width":390,"height":844})
                    expect(page.locator("#role-dashboard")).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    stage = "logout"
                    page.locator("#logout").click()
                    expect(page.locator("#password-form")).to_be_visible()
                    rows.append({"role":role,"passed":True,"duration_ms":round((monotonic()-started)*1000)})
                except Exception as exc:
                    rows.append({"role":role,"passed":False,"stage":stage,"error_type":type(exc).__name__,"login_http_statuses":login_statuses,"duration_ms":round((monotonic()-started)*1000)})
                finally:
                    context.close()
        finally:
            browser.close()
    result = {"scope":"remote_demo_browser_read_only","target":args.target,"url":url,
              "timestamp_utc":datetime.now(timezone.utc).isoformat(),
              "recipe_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
              "passed":sum(r["passed"] for r in rows),"total":len(selected),"roles":rows,
              "limitations":["No clinical validation","No physical voice or vision test","No business mutation tested","Deployment SHA not independently attested"]}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
    return 0 if result["passed"] == len(selected) else 1

if __name__ == "__main__":
    raise SystemExit(main())
