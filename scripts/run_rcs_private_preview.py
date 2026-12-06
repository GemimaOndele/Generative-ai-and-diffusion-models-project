"""Private, synthetic-only preview. Requires a reviewed HTTPS reverse proxy."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from wsgiref.simple_server import make_server

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from rcs.demo_api import make_app,make_credentials,QuietHandler
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.multimodal_demo import run as build_lake
from rcs.ai4i_snapshot import read_ai4i_snapshot
from rcs.preview_gateway import make_preview_gateway

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--ai4i-csv",type=Path,default=ROOT/"data/raw/ai4i2020.csv")
    args=parser.parse_args()
    # No default passwords, no tokens.json, no secret output. Only a disposable
    # environment provisioned by an authorized operator can start this profile.
    try:
        if os.environ.get("RCS_PREVIEW_APPROVED")!="yes":
            raise ValueError("approval missing")
        host=os.environ["RCS_PREVIEW_HOST"]
        edge=os.environ["RCS_PREVIEW_EDGE_TOKEN"]
        passwords=json.loads(os.environ["RCS_PREVIEW_PASSWORDS_JSON"])
        if not isinstance(passwords,dict):
            raise ValueError("invalid credential configuration")
        with tempfile.TemporaryDirectory(prefix="rcs-private-preview-") as tmp:
            root=Path(tmp)
            lake=root/"lake";build_lake(lake)
            csv_path=args.ai4i_csv
            if csv_path.is_file():
                read_ai4i_snapshot(csv_path)
            else:
                csv_path=None
            _,identities=make_credentials()
            app=make_app(identities,SQLiteDemoWorkflow(root/"state"),lake_dir=lake,ai4i_csv=csv_path,private_preview_passwords=passwords)
            gateway=make_preview_gateway(app,host,edge)
            print("Private preview configuration checked; synthetic data only.",flush=True)
            if args.prepare_only:
                return
            with make_server("127.0.0.1",8765,gateway,handler_class=QuietHandler) as server:
                print("Backend loopback ready; use the approved TLS edge.",flush=True)
                server.serve_forever()
    except (KeyError,ValueError,TypeError):
        parser.error("Private preview refused: approval, hostname, edge and nine unique private credentials required.")
if __name__=="__main__":
    main()
