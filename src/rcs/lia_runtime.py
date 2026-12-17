"""Pinned browser runtime for Lia's on-device voice and vision (no model weights).

The JavaScript/WebAssembly runtime (ONNX Runtime Web, Transformers.js, eSpeak-NG
phonemizer, Silero VAD graph) is installed at build time from the npm registry,
verified against the registry's SHA-512 integrity and the SHA-256 below, then
served by demo_api under /vendor/lia-runtime-1/. It is NOT committed (see
.gitignore). Model weights are never installed here: the browser downloads them
from Hugging Face at pinned revisions (src/rcs/ui/lia_models.json).
"""
import base64
import hashlib
import io
import tarfile
from pathlib import Path
from urllib.request import Request, urlopen

DIRECTORY = "lia-runtime-1"
TARGET = Path(__file__).resolve().parent / "ui" / "vendor" / DIRECTORY
GLOBAL_PATCH = b"\nself.createPiperPhonemize=createPiperPhonemize;\n"

PACKAGES = {
    "@huggingface/transformers@4.3.2": (
        "https://registry.npmjs.org/@huggingface/transformers/-/transformers-4.3.2.tgz",
        "sha512-V3+dqf3iWlRYJ9I9GreM3zGQd0lAXnnoPeddmkOQYWAEE4l/+Fi6p7tx/qVUJlKQgLXGim2W76rTOzz+eC0i7g==",
        "Apache-2.0"),
    "onnxruntime-web@1.31.0-dev.20260914-8d85527a0": (
        "https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.31.0-dev.20260914-8d85527a0.tgz",
        "sha512-Iy7rtadoBgxS/LLvDr3QW38DB1PNXRnr0GJMcL0TAt7c9qjgVQl83UlGCVyeAnK2InpmW8Uc3PL8XIuqtDeF6g==",
        "MIT"),
    "@diffusionstudio/piper-wasm@1.0.0": (
        "https://registry.npmjs.org/@diffusionstudio/piper-wasm/-/piper-wasm-1.0.0.tgz",
        "sha512-4Hgh7wJ1PuGEVgVi1CpducESnyXwjFRJN4zXjYRpxgquM+Zh6Eqq8ZaiGpCKm4yXvT1Y2SPQXbv0dEckFD9NaQ==", "MIT wrapper; embeds eSpeak-NG (GPL-3.0-or-later) and piper-phonemize (MIT)"),
    "@ricky0123/vad-web@0.0.31": (
        "https://registry.npmjs.org/@ricky0123/vad-web/-/vad-web-0.0.31.tgz",
        "sha512-ePVq8TvB21sdHSxVMZOEIf9JVa7MAYpaIaNXeGgsPOiMCN8xbPCdF2LS5aYj7VRR3ZxzutedgV9ZplV65IA1Fg==", "ISC; Silero VAD v5 graph MIT"),
}

# served name: (package, path inside the tarball, sha256 of the served bytes)
ASSETS = {
    "transformers.min.js": ("@huggingface/transformers@4.3.2", "package/dist/transformers.min.js",
                            "8b5a3171f8876bab2b1820a7d65eb87628e3d30bb5ea85b9dd398e76eb34decb"),
    "ort.min.mjs": ("onnxruntime-web@1.31.0-dev.20260914-8d85527a0", "package/dist/ort.min.mjs",
                    "e000c8bc059ddaf10eab26bce50d2175fde55dc648e3e14f2106252ffb7b215f"),
    "ort-wasm-simd-threaded.asyncify.mjs": ("onnxruntime-web@1.31.0-dev.20260914-8d85527a0",
                                            "package/dist/ort-wasm-simd-threaded.asyncify.mjs",
                                            "0966b6105cd936744498aa60df7a22cbd47af3374dbc64a9ab561c08a71e3611"),
    "ort-wasm-simd-threaded.asyncify.wasm": ("onnxruntime-web@1.31.0-dev.20260914-8d85527a0",
                                             "package/dist/ort-wasm-simd-threaded.asyncify.wasm",
                                             "49871f5a4409519797e127440868a6d1923339d9185907f301a5b2a1d90af082"),
    "ort-wasm-simd-threaded.jsep.mjs": ("onnxruntime-web@1.31.0-dev.20260914-8d85527a0",
                                        "package/dist/ort-wasm-simd-threaded.jsep.mjs",
                                        "c2f80e915e9df63289788a99d434d8c4e00e64e9c1f030f4b80b022458dd2c99"),
    "ort-wasm-simd-threaded.jsep.wasm": ("onnxruntime-web@1.31.0-dev.20260914-8d85527a0",
                                         "package/dist/ort-wasm-simd-threaded.jsep.wasm",
                                         "62ff86b2f2fa3a79eb87a7e4720e8ea9051942bf975f314181bf7dcef2feac06"),
    # Only patch: expose the Emscripten factory to module workers (one appended line).
    "piper_phonemize.js": ("@diffusionstudio/piper-wasm@1.0.0", "package/build/piper_phonemize.js",
                           "31afded70c2709f6ed1d3a2603dd2d1dd614cb93ddd03ce83181d22785c8934b"),
    "piper_phonemize.wasm": ("@diffusionstudio/piper-wasm@1.0.0", "package/build/piper_phonemize.wasm",
                             "b777cd107a91d2bcc6a1ea46f2c26a662a7407394fe84589198aeaa83dd7a9d6"),
    "piper_phonemize.data": ("@diffusionstudio/piper-wasm@1.0.0", "package/build/piper_phonemize.data",
                             "29f1025eb23a5b5c192cd14a6efbce4509402ff265405072ee6f7d1a09b78f8c"),
    "silero_vad_v5.onnx": ("@ricky0123/vad-web@0.0.31", "package/dist/silero_vad_v5.onnx",
                           "2623a2953f6ff3d2c1e61740c6cdb7168133479b267dfef114a4a3cc5bdd788f"),
}
CONTENT_TYPES = {"js": "application/javascript", "mjs": "application/javascript", "wasm": "application/wasm",
                 "data": "application/octet-stream", "onnx": "application/octet-stream"}
_verified = {}


def served_path(name):
    return "/vendor/" + DIRECTORY + "/" + name


def read_asset(name, root=None):
    """Return the asset bytes if installed and intact, else None (fail closed)."""
    if name not in ASSETS:
        return None
    path = (root or TARGET) / name
    try:
        stat = path.stat()
        payload = path.read_bytes()
    except OSError:
        return None
    key = (str(path), stat.st_size, stat.st_mtime_ns)
    if _verified.get(key) is not True:
        if hashlib.sha256(payload).hexdigest() != ASSETS[name][2]:
            return None
        _verified[key] = True
    return payload


def status(root=None):
    root = root or TARGET
    missing = [name for name in ASSETS if not (root / name).is_file()]
    return {"installed": not missing, "directory": DIRECTORY, "missing": missing,
            "bytes": sum((root / n).stat().st_size for n in ASSETS if (root / n).is_file())}


def _fetch(url, opener=urlopen):
    with opener(Request(url, headers={"User-Agent": "rcs-lia-runtime-installer"}), timeout=120) as response:
        return response.read()


def install(root=None, opener=urlopen):
    root = root or TARGET
    root.mkdir(parents=True, exist_ok=True)
    wanted = {}
    for name, (package, member, _) in ASSETS.items():
        wanted.setdefault(package, []).append((name, member))
    for package, members in wanted.items():
        url, integrity, _ = PACKAGES[package]
        raw = _fetch(url, opener)
        algo, expected = integrity.split("-", 1)
        if base64.b64encode(hashlib.new(algo, raw).digest()).decode() != expected:
            raise ValueError("registry integrity mismatch for " + package)
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
            for name, member in members:
                data = archive.extractfile(member).read()
                if name == "piper_phonemize.js":
                    data += GLOBAL_PATCH
                if hashlib.sha256(data).hexdigest() != ASSETS[name][2]:
                    raise ValueError("pinned hash mismatch for " + name)
                (root / name).write_bytes(data)
    return status(root)
