"""Lia on-device voice and vision: pinned models, pinned runtime, routes and CSP.

No model is run here (see scripts/lia_voice_vision_recipe.py for the browser proof).
These tests check what the server guarantees: exact pins, licences recorded,
weights never in the repository, runtime served only when intact, and the CSP
opening limited to the Hugging Face model hosts.
"""
import base64
import hashlib
import io
import json
import re
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults

from rcs import demo_api, lia_runtime
from rcs.demo_api import make_app, make_credentials, UI

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((UI.parent / "lia_models.json").read_text(encoding="utf-8"))
SHA1 = re.compile(r"[0-9a-f]{40}")


def get(app, path):
    env = {}
    setup_testing_defaults(env)
    env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", QUERY_STRING="")
    captured = {}
    body = b"".join(app(env, lambda status, headers, exc_info=None: captured.update(status=status, headers=dict(headers))))
    return int(captured["status"].split()[0]), captured["headers"], body


class ManifestTests(unittest.TestCase):
    def test_every_model_is_pinned_to_an_exact_revision_with_a_licence(self):
        specs = [MANIFEST["stt"]["standard"], MANIFEST["stt"]["light"], MANIFEST["tts"]["piper"],
                 MANIFEST["tts"]["kokoro"], MANIFEST["vision"]]
        for spec in specs:
            self.assertRegex(spec["revision"], SHA1, spec["repo"])
            self.assertTrue(spec.get("license") or spec.get("license_code"), spec["repo"])
        self.assertEqual(MANIFEST["hub"], "https://huggingface.co/")

    def test_voices_cover_both_languages_and_genders_with_open_licences(self):
        piper = MANIFEST["tts"]["piper"]["voices"]
        for lang in ("fr", "en"):
            genders = {v["gender"] for v in piper if v["lang"] == lang}
            self.assertEqual(genders, {"female", "male"}, lang)
        for voice in piper:
            self.assertRegex(voice["sha256"], r"^[0-9a-f]{64}$")
            self.assertIn(voice["data_license"], {"CC-BY-4.0", "CC-BY-SA-4.0", "public domain", "CC0"})
        ids = {v["id"] for v in piper} | {v["id"] for v in MANIFEST["tts"]["kokoro"]["voices"]}
        self.assertEqual(len(ids), len(piper) + len(MANIFEST["tts"]["kokoro"]["voices"]))
        # Voices with non-commercial, AGPL or research-only data stay excluded.
        paths = " ".join(v["path"] for v in piper)
        for excluded in ("tom", "ryan", "hfc", "lessac"):
            self.assertNotIn(excluded, paths)
        self.assertEqual(MANIFEST["tts"]["kokoro"]["requires"], "webgpu")

    def test_no_model_weights_or_runtime_are_tracked_by_git(self):
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        heavy = [p for p in tracked if p.endswith((".onnx", ".safetensors", ".bin", ".gguf"))
                 or p.startswith("src/rcs/ui/vendor/" + lia_runtime.DIRECTORY)]
        self.assertEqual(heavy, [])
        self.assertIn("src/rcs/ui/vendor/" + lia_runtime.DIRECTORY + "/",
                      (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())


class RuntimeTests(unittest.TestCase):
    def test_assets_are_pinned_to_registry_packages(self):
        for name, (package, member, sha) in lia_runtime.ASSETS.items():
            self.assertIn(package, lia_runtime.PACKAGES, name)
            self.assertTrue(member.startswith("package/"), name)
            self.assertRegex(sha, r"^[0-9a-f]{64}$")
            self.assertIn(name.rsplit(".", 1)[1], lia_runtime.CONTENT_TYPES)
        for url, integrity, licence in lia_runtime.PACKAGES.values():
            self.assertTrue(url.startswith("https://registry.npmjs.org/"), url)
            self.assertTrue(integrity.startswith("sha512-"), url)
            self.assertTrue(licence)

    def test_read_asset_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(lia_runtime.read_asset("ort.min.mjs", root))
            (root / "ort.min.mjs").write_bytes(b"tampered")
            self.assertIsNone(lia_runtime.read_asset("ort.min.mjs", root))
            self.assertIsNone(lia_runtime.read_asset("../lia_models.json", root))
            self.assertFalse(lia_runtime.status(root)["installed"])

    def test_installer_rejects_a_package_that_does_not_match_the_registry_integrity(self):
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode="w:gz") as archive:
            data = b"console.log('not the pinned build')"
            info = tarfile.TarInfo("package/dist/transformers.min.js")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        raw = payload.getvalue()

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "registry integrity"):
            lia_runtime.install(Path(tmp), opener=lambda request, timeout: Response(raw))
        # Matching registry integrity but wrong content is refused by the SHA-256 pin.
        forged = "sha512-" + base64.b64encode(hashlib.sha512(raw).digest()).decode()
        package = "@huggingface/transformers@4.3.2"
        url, _, licence = lia_runtime.PACKAGES[package]
        only = {"transformers.min.js": lia_runtime.ASSETS["transformers.min.js"]}
        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(lia_runtime.PACKAGES, {package: (url, forged, licence)}), \
                patch.object(lia_runtime, "ASSETS", only), \
                self.assertRaisesRegex(ValueError, "pinned hash"):
            lia_runtime.install(Path(tmp), opener=lambda request, timeout: Response(raw))


class RouteTests(unittest.TestCase):
    def setUp(self):
        _, identities = make_credentials()
        self.app = make_app(identities)

    def test_controller_workers_and_manifest_are_served(self):
        for path in demo_api.LIA_STATIC:
            code, headers, body = get(self.app, path)
            self.assertEqual(code, 200, path)
            self.assertTrue(body)
            self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(json.loads(get(self.app, "/lia_models.json")[2]), MANIFEST)

    def test_runtime_is_served_only_when_installed_and_intact(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(lia_runtime, "TARGET", Path(tmp)):
            code, _, body = get(self.app, lia_runtime.served_path("ort.min.mjs"))
            self.assertEqual(code, 503)
            self.assertIn(b"approved_asset_unavailable", body)
        if lia_runtime.status()["installed"]:
            code, headers, body = get(self.app, lia_runtime.served_path("silero_vad_v5.onnx"))
            self.assertEqual(code, 200)
            self.assertEqual(hashlib.sha256(body).hexdigest(), lia_runtime.ASSETS["silero_vad_v5.onnx"][2])
            self.assertIn("immutable", headers["Cache-Control"])
        for path in ("/vendor/lia-runtime-1/NOTICE.md", "/vendor/lia-runtime-1/../lia_models.json",
                     "/vendor/lia-runtime-1/sub/ort.min.mjs", "/vendor/lia-runtime-0/ort.min.mjs"):
            self.assertNotEqual(get(self.app, path)[0], 200, path)

    def test_csp_opens_only_the_model_hosts(self):
        _, headers, _ = get(self.app, "/")
        csp = headers["Content-Security-Policy"]
        self.assertIn("connect-src 'self' https://huggingface.co https://*.hf.co;", csp)
        self.assertIn("script-src 'self' 'wasm-unsafe-eval';", csp)
        self.assertNotIn("'unsafe-eval'", csp.replace("'wasm-unsafe-eval'", ""))
        self.assertNotIn("unsafe-inline", csp)

    def test_page_loads_the_controller_before_the_assistant(self):
        html = get(self.app, "/")[2].decode()
        self.assertLess(html.index('src="/lia_local.js"'), html.index('src="/equipment_ui.js"'))
        gateway = (ROOT / "src" / "rcs" / "render_gateway.py").read_text(encoding="utf-8")
        self.assertIn("'/lia_local.js'", gateway)


if __name__ == "__main__":
    unittest.main()
