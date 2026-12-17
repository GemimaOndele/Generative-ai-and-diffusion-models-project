"""Install Lia's pinned browser runtime (no model weights) from the npm registry.

Run at build time (CI, Render build command once the team approves it):
    python scripts/fetch_lia_runtime.py
Every tarball is checked against the registry SHA-512 integrity and every served
file against a pinned SHA-256 (src/rcs/lia_runtime.py). Nothing is committed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.lia_runtime import install

if __name__ == "__main__":
    print(json.dumps(install(), ensure_ascii=False))
