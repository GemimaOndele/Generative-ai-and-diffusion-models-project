"""Acquire and verify AI4I 2020 from UCI (CC BY 4.0)."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from rcs.ai4i_snapshot import ARCHIVE_URL as URL, SHA256 as EXPECTED, acquire_ai4i_snapshot
DEST=ROOT/"data"/"raw"/"ai4i2020.csv"

def main():
    report=acquire_ai4i_snapshot(DEST,timeout=60)
    print(f"OK {DEST} sha256={EXPECTED} rows={report['rows']}")

if __name__=="__main__":
    main()
