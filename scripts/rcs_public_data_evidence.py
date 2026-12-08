"""Acquire public research evidence, never patient data or raw device narratives.

Bounded reads, no credentials. Raw RWTH archive stays in a temporary directory.
A partial result is explicitly marked and is not a successful ingestion.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZipFile, BadZipFile
from datetime import datetime, timezone
from rcs.public_vigilance import QUERIES, vigilance

URL = "https://publications.rwth-aachen.de/record/1038619/files/Dataset.zip"
MAX_BYTES = 192 * 1024 * 1024

def rwth():
    with tempfile.TemporaryDirectory() as root:
        path = Path(root) / "dataset.zip"
        digest = hashlib.sha256()
        size = 0
        with urlopen(Request(URL, headers={"User-Agent":"RoboCare-Sentinel/1.0"}),timeout=25) as source, path.open("wb") as target:
            while chunk := source.read(1024*1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ValueError("archive exceeds acquisition budget")
                digest.update(chunk)
                target.write(chunk)
        with ZipFile(path) as archive:
            members = [x for x in archive.infolist() if not x.is_dir() and x.filename.lower().endswith(".jsonl")]
            if not members or len(members)>500:
                raise ValueError("unexpected recording inventory")
            # Verify only a bounded sample; do not extract paths or expose raw records.
            inspected = valid = invalid = 0
            keys = set()
            for item in members[:4]:
                with archive.open(item) as lines:
                    for _ in range(250):
                        line = lines.readline(65537)
                        if not line:
                            break
                        inspected += 1
                        if len(line)>65536:
                            invalid += 1
                            break
                        try:
                            row=json.loads(line)
                            if not isinstance(row,dict):
                                raise ValueError()
                            valid += 1
                            keys.update(str(k)[:80] for k in row)
                        except (ValueError,TypeError):
                            invalid += 1
        return {"status":"sample_validated" if valid and not invalid else "sample_invalid",
                "archive_bytes":size,"sha256":digest.hexdigest(),"recordings":len(members),
                "sample_records":inspected,"valid_json_objects":valid,"invalid":invalid,
                "field_names":sorted(keys)[:80],"scope":"public_manikin_bench_recording_sample",
                "source":URL,"doi":"10.18154/RWTH-2026-06634","raw_redistributed":False,
                "limitation":"Not a full ingestion, not live telemetry and not a validated clinical model."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--rwth",action="store_true")
    args=parser.parse_args()
    evidence={"checked_utc":datetime.now(timezone.utc).isoformat(),
              "fda":[vigilance(device) for device in QUERIES],
              "rwth":{"status":"not_requested"}}
    if args.rwth:
        try:
            evidence["rwth"]=rwth()
        except (OSError,ValueError,RuntimeError,EOFError,BadZipFile) as exc:
            evidence["rwth"]={"status":"unavailable","error_type":type(exc).__name__,"source":URL}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"fda_statuses":[x["status"] for x in evidence["fda"]],"rwth_status":evidence["rwth"]["status"]}))
    # An unavailable provider is an explicit result, not fabricated evidence.

if __name__=="__main__":
    main()
