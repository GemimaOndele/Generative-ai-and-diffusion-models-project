"""Acquire a pinned audiovisual candidate for private research review, never publish it."""
import argparse,hashlib,json,subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,build_opener,HTTPRedirectHandler

ITEM={"id":"AV-CNC-01","source":"https://commons.wikimedia.org/wiki/File:CNC_lathe.webm","url":"https://upload.wikimedia.org/wikipedia/commons/8/86/CNC_lathe.webm","author":"Vandurit inserti","license":"CC BY 3.0","license_url":"https://creativecommons.org/licenses/by/3.0/","sha1":"5b0bb7cc41a62c2baed1784abe255fb1a7ccb8db","bytes":2040891,"scope":"industrial_non_medical_review","content_review":"Audio and video streams must be verified; full content and original machine sound not certified; manufacturer ND."}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected redirect")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--allow-source-unavailable", action="store_true",
                   help="Record temporary upstream HTTP errors and skip the optional candidate")
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    if a.out.resolve().is_relative_to(root):
        p.error("Use a private review directory outside the repository")
    a.out.mkdir(parents=True,exist_ok=True)
    try:
        request = Request(ITEM["url"], headers={
            "User-Agent": "RoboCare-Sentinel-ECE-Research/1.0 (academic audiovisual verification)"
        })
        with build_opener(NoRedirect).open(request, timeout=45) as response:
            raw = response.read(ITEM["bytes"] + 1)
    except HTTPError as error:
        if not a.allow_source_unavailable or error.code not in {429, 502, 503, 504}:
            raise
        report = {"id": ITEM["id"], "status": "source_unavailable", "http_status": error.code,
                  "decode_pass": False, "publication_authorized": False}
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"::warning::Optional AV candidate not acquired (HTTP {error.code}).")
        return
    if len(raw)!=ITEM["bytes"] or hashlib.sha1(raw).hexdigest()!=ITEM["sha1"]:
        raise ValueError("Source integrity mismatch")
    path=a.out/"AV-CNC-01.webm"
    if path.exists() and path.read_bytes()!=raw:
        raise ValueError("Refusing to overwrite review file")
    path.write_bytes(raw)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],text=True))
    video=[x for x in probe["streams"] if x.get("codec_type")=="video"]
    audio=[x for x in probe["streams"] if x.get("codec_type")=="audio"]
    if not video or not audio: raise ValueError("Both original container tracks required")
    # Decode both streams in full; this is a technical check, not a human content review.
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-map","0:a:0","-f","null","-"],check=True)
    result={**ITEM,"sha256":hashlib.sha256(raw).hexdigest(),"video":{"codec":video[0]["codec_name"],"width":video[0]["width"],"height":video[0]["height"]},"audio":{"codec":audio[0]["codec_name"],"sample_rate":audio[0].get("sample_rate"),"channels":audio[0].get("channels")},"duration":float(probe["format"]["duration"]),"decode_pass":True,"content_review_complete":False,"manufacturer":"ND","publication_authorized":False}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
