"""Acquire only two pinned Commons media files into a local review area.
Not a generic downloader or data lake importer; never publish raw files automatically.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import build_opener, HTTPRedirectHandler, Request

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"planning/rcs26_equipment_media_candidates.json"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect; re-audit source")

def verify(data, item):
    if len(data)!=item["bytes"] or hashlib.sha1(data).hexdigest()!=item["sha1"]:
        raise ValueError("Source size or published SHA-1 mismatch")
    if item["modality"]=="image" and not data.startswith(b"\xff\xd8\xff"):
        raise ValueError("Expected JPEG")
    if item["modality"]=="video" and not data.startswith(b"OggS"):
        raise ValueError("Expected Ogg video")
    return hashlib.sha256(data).hexdigest()

def acquire(out):
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    opener=build_opener(NoRedirect)
    for item in manifest["items"]:
        req=Request(item["url"],headers={"User-Agent":"RoboCare-Sentinel-ECE-Research/1.0 (academic media acquisition; one-time verification)"})
        with opener.open(req,timeout=45) as response:
            data=response.read(item["bytes"]+1)
        sha256=verify(data,item)
        # Keep review assets outside git in a dedicated local directory.
        destination=out/item["filename"]
        if destination.exists():
            if destination.read_bytes()!=data:
                raise ValueError("Refusing to overwrite review file")
        else:
            with destination.open("xb") as f:
                f.write(data)
        records.append({"id":item["id"],"modality":item["modality"],"source":item["source"],
                        "author":item["author"],"license":manifest["license"],"bytes":len(data),
                        "sha1_verified":item["sha1"],"sha256":sha256,
                        "status":"acquired_for_review_not_published","content_review":item["content_review"]})
    return {"scope":manifest["scope"],"items":records,"model_validation":False,
            "publication_authorized":False,"license_url":manifest["license_url"]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True,help="Dedicated private directory outside the repository")
    parser.add_argument("--report",type=Path,required=True,help="JSON provenance report")
    args=parser.parse_args()
    if args.out.resolve().is_relative_to(ROOT):
        parser.error("Use a private directory outside the repository")
    result=acquire(args.out)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))

if __name__=="__main__":
    main()
