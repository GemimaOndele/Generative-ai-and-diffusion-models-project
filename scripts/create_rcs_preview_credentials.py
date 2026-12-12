"""Generate private preview credentials into a NEW file outside Git; never print them."""
import argparse,json,os,secrets
from pathlib import Path

NAMES=("admin","responsable","technicien","medecin","manipulateur","sage-femme","finance","achats","fournisseur")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    p.add_argument("--host",required=True)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    if a.destination.resolve().is_relative_to(root):
        p.error("Destination must be outside the repository")
    values={"RCS_PREVIEW_APPROVED":"no","RCS_PREVIEW_HOST":a.host,"RCS_PREVIEW_EDGE_TOKEN":secrets.token_urlsafe(32),"RCS_PREVIEW_PASSWORDS_JSON":json.dumps({n:secrets.token_urlsafe(32) for n in NAMES},separators=(",",":"))}
    with os.fdopen(os.open(a.destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:
        for k,v in values.items():
            f.write(k+"="+v+"\n")
    print("Private configuration generated outside Git; approval remains NO.")
if __name__=="__main__":
    main()
