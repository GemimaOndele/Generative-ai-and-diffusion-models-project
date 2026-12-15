from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "src" / "rcs" / "ui"
REACT = UI / "react"


class ReactWorkspaceTests(unittest.TestCase):
    def test_build_configuration_is_pinned_and_local(self):
        package = (ROOT / "package.json").read_text(encoding="utf-8")
        config = (REACT / "vite.config.mjs").read_text(encoding="utf-8")
        self.assertIn('"react": "19.1.1"', package)
        self.assertIn('"react-dom": "19.1.1"', package)
        self.assertIn('"vite": "7.1.12"', package)
        self.assertIn('entryFileNames: "app.mjs"', config)
        self.assertIn('assetFileNames: "app.css"', config)

    def test_react_shell_is_mounted_without_replacing_legacy_controls(self):
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        self.assertIn('id="rcs-react-command-bar"', html)
        self.assertIn('href="/app.css"', html)
        self.assertIn('src="/app.mjs"', html)
        for required in ("id=\"theme-toggle\"", "id=\"session-panel\"", "id=\"workspace\"", "id=\"nav-inventory\""):
            self.assertIn(required, html)

    def test_design_tokens_and_accessibility_are_present(self):
        css = (REACT / "design-system.css").read_text(encoding="utf-8")
        for token in ("--rcs-brand-950", "--rcs-surface", "--rcs-border", "--rcs-radius-lg", "--rcs-shadow-sm"):
            self.assertIn(token, css)
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("max-width: 760px", css)
        self.assertIn('data-theme="dark"', css)

    def test_navigation_events_keep_react_and_existing_navigation_in_sync(self):
        js = (UI / "demo_roles.js").read_text(encoding="utf-8")
        self.assertIn('new CustomEvent("rcs:navigate"', js)
        self.assertIn('new CustomEvent("rcs:workspace-ready"', js)

    def test_compiled_assets_are_emitted(self):
        bundle = UI / "dist" / "app.mjs"
        stylesheet = UI / "dist" / "app.css"
        self.assertTrue(bundle.is_file(), "Vite must emit app.mjs")
        self.assertTrue(stylesheet.is_file(), "Vite must emit app.css")
        self.assertIn("rcs-module-search", bundle.read_text(encoding="utf-8"))
        self.assertIn("--rcs-brand-950", stylesheet.read_text(encoding="utf-8"))

    def test_server_serves_the_built_assets(self):
        api = (ROOT / "src" / "rcs" / "demo_api.py").read_text(encoding="utf-8")
        self.assertIn('"/app.mjs"', api)
        self.assertIn('"/app.css"', api)
        render = (ROOT / "scripts" / "run_rcs_render_preview.py").read_text(encoding="utf-8")
        self.assertIn("dist", render)
        self.assertIn("app.mjs", render)


if __name__ == "__main__":
    unittest.main()
