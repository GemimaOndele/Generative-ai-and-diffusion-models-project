"""Lia OCR: pinned Tesseract assets served by the app with integrity checks."""
import hashlib
import io
from unittest.mock import patch
import unittest
from wsgiref.util import setup_testing_defaults

from rcs import demo_api
from rcs.demo_api import make_app, make_credentials, OCR_VENDOR, OCR_VENDOR_DIR, UI


def get(app, path):
    env = {}
    setup_testing_defaults(env)
    env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", QUERY_STRING="")
    captured = {}
    body = b"".join(app(env, lambda status, headers, exc_info=None: captured.update(status=status, headers=dict(headers))))
    return int(captured["status"].split()[0]), captured["headers"], body


class OcrAssetTests(unittest.TestCase):
    def setUp(self):
        _, identities = make_credentials()
        self.app = make_app(identities)

    def test_every_pinned_asset_is_served_intact_and_cacheable(self):
        self.assertEqual(len(OCR_VENDOR), 6)
        types = {"js": "application/javascript", "wasm": "application/wasm", "gz": "application/octet-stream"}
        for path, sha in OCR_VENDOR.items():
            code, headers, body = get(self.app, path)
            self.assertEqual(code, 200, path)
            self.assertEqual(hashlib.sha256(body).hexdigest(), sha, path)
            self.assertEqual(headers["Content-Type"], types[path.rsplit(".", 1)[1]])
            self.assertIn("immutable", headers["Cache-Control"])
            self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertTrue((UI.parent / "vendor" / OCR_VENDOR_DIR / "NOTICE.md").is_file())

    def test_csp_allows_wasm_and_same_origin_workers_only(self):
        _, headers, _ = get(self.app, "/")
        csp = headers["Content-Security-Policy"]
        self.assertIn("script-src 'self' 'wasm-unsafe-eval';", csp)
        self.assertIn("worker-src 'self';", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("'unsafe-eval'", csp.replace("'wasm-unsafe-eval'", ""))

    def test_unknown_or_traversal_paths_are_not_served(self):
        for path in ("/vendor/" + OCR_VENDOR_DIR + "/NOTICE.md", "/vendor/" + OCR_VENDOR_DIR + "/deu.traineddata.gz",
                     "/vendor/" + OCR_VENDOR_DIR + "/../../demo_api.py", "/vendor/tesseract-6.0.0/worker.min.js"):
            self.assertNotEqual(get(self.app, path)[0], 200, path)

    def test_tampered_asset_is_refused(self):
        path = next(iter(OCR_VENDOR))
        with patch.dict(demo_api.OCR_VENDOR, {path: "0" * 64}):
            code, _, body = get(self.app, path)
        self.assertEqual(code, 503)
        self.assertIn(b"approved_asset_unavailable", body)
