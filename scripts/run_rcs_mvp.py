"""Start the synthetic RoboCare local MVP with an optional persistent ticket directory.

No cloud deployment, no patient data and no machine control. Optional download
uses the existing pinned UCI script; no other network requests are performed.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from rcs.multimodal_demo import run as build_lake
from rcs.ai4i_snapshot import read_ai4i_snapshot
from rcs import demo_api
from rcs.demo_persistence import SQLiteDemoWorkflow

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ai4i-csv",type=Path,default=ROOT/"data/raw/ai4i2020.csv",help="Existing verified UCI CSV")
    parser.add_argument("--download-ai4i",action="store_true",help="Explicitly download the pinned public UCI dataset")
    parser.add_argument("--prepare-only",action="store_true",help="Check startup data without serving HTTP")
    parser.add_argument("--state-dir", type=Path, help="Local directory for tickets and workflow audit across restarts")
    args=parser.parse_args()
    if args.download_ai4i:
        subprocess.run([sys.executable,str(ROOT/"scripts/download_ai4i.py")],cwd=ROOT,check=True)
    csv_path=args.ai4i_csv.expanduser().resolve()
    verified=False
    if csv_path.is_file():
        try:
            snapshot=read_ai4i_snapshot(csv_path)
            verified=True
            print(f"AI4I verified: {snapshot['rows']} rows, {snapshot['failure_labels']} failure labels",flush=True)
        except (OSError,ValueError,UnicodeError,KeyError):
            parser.error("AI4I exists but is not the pinned public dataset; refusing to start with it.")
    else:
        print("AI4I not present; its panel will be unavailable. Use --download-ai4i to acquire it.",flush=True)
    with tempfile.TemporaryDirectory(prefix="rcs-local-workspace-") as root:
        lake=Path(root)/"lake"
        result=build_lake(lake)
        print(f"Local synthetic lake ready: {result['objects']} objects",flush=True)
        state_dir = args.state_dir.expanduser() if args.state_dir else Path(root) / "state"
        if args.prepare_only:
            SQLiteDemoWorkflow(state_dir)
            return
        sys.argv=[sys.argv[0],"--state-dir",str(state_dir),"--lake-dir",str(lake),"--demo-password-login"]
        if verified:
            sys.argv.extend(["--ai4i-csv",str(csv_path)])
        print("Open http://127.0.0.1:8765 ; Ctrl+C stops the server.", flush=True)
        if args.state_dir:
            print("Tickets and workflow audit retained locally. Accounts and sessions remain temporary.", flush=True)
        else:
            print("Local demonstration state is temporary.", flush=True)
        demo_api.main()

if __name__=="__main__":
    main()

