"""CLI for the bounded offline preference learning experiment."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.reward_learning import fit, selftest, features, TRAIN, TEST, CASES, VERSION

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--self-test",action="store_true")
    group.add_argument("--human-export",type=Path)
    args=p.parse_args()
    print(json.dumps(selftest() if args.self_test else fit(json.loads(args.human_export.read_text())),indent=2))
