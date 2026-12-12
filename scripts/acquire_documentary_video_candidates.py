"""Download two documentary candidates, not an automatic publication pipeline."""
import hashlib, html, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError

SOURCES = {
    "US-PHANTOM-01": "Imaging video taken on a COVID-19 lung ultrasound phantom.webm",
    "VENT-RESEARCH-01": "Video of non-powered turbine ventilator.webm",
}
UA = "RoboCareSentinelAcademicReview/1.0 (https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project)"
ALLOWED = {"CC BY 2.0","CC BY 3.0","CC BY 4.0","CC BY-SA 3.0","CC BY-SA 4.0","CC0 1.0"}
def read(url, limit):
    with urlopen(Request(url,headers={"User-Agent":UA}),timeout=30) as f:
        p=urlsplit(f.geturl())
        if p.scheme!="https" or p.hostname not in {"commons.wikimedia.org","upload.wikimedia.org"}:raise ValueError("unexpected host")
        raw=f.read(limit+1)
        if len(raw)>limit:raise ValueError("size limit")
        return raw
def clean(s):return html.unescape(re.sub(r"<[^>]*>","",s)).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def probe(p):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(p)]))
def run(out):
    out.mkdir(parents=True,exist_ok=True)
    records=[];errors=[]
    for ident,title in SOURCES.items():
        try:
            url="https://commons.wikimedia.org/w/api.php?"+urlencode({"action":"query","format":"json","prop":"imageinfo","iiprop":"url|size|sha1|extmetadata","titles":"File:"+title})
            pages=json.loads(read(url,2_000_000))["query"]["pages"]
            info=next(iter(pages.values()))["imageinfo"][0];meta=info["extmetadata"]
            license=clean(meta["LicenseShortName"]["value"]);author=clean(meta["Artist"]["value"])
            if license not in ALLOWED or not author or not meta.get("LicenseUrl",{}).get("value"):raise ValueError("license or author not approved")
            if info["size"]>25_000_000:raise ValueError("source too large")
            original=out/(ident+".original.webm");original.write_bytes(read(info["url"],25_000_000))
            if original.stat().st_size!=info["size"]:raise ValueError("source size mismatch")
            # MediaWiki SHA1 is hexadecimal for imageinfo.
            expected=info["sha1"]
            if re.fullmatch(r"[a-f0-9]{40}",expected) and hashlib.sha1(original.read_bytes()).hexdigest()!=expected:raise ValueError("source digest mismatch")
            raw_probe=probe(original);duration=float(raw_probe["format"]["duration"])
            if not 0<duration<=180:raise ValueError("duration outside review limit")
            derivative=out/(ident+".webm")
            # Retain audio, if present, only in the review artifact; no artificial sound.
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(original),"-map","0:v:0","-map","0:a:0?","-map_metadata","-1","-vf","scale='min(640,iw)':-2","-c:v","libvpx-vp9","-b:v","0","-crf","35","-c:a","libopus","-b:a","64k",str(derivative)],check=True,timeout=90)
            subprocess.run(["ffmpeg","-v","error","-i",str(derivative),"-f","null","-"],check=True,timeout=60)
            for i,frac in enumerate([.05,.25,.5,.75,.95]):
                subprocess.run(["ffmpeg","-v","error","-y","-ss",str(duration*frac),"-i",str(derivative),"-frames:v","1",str(out/f"{ident}-{i}.jpg")],check=True,timeout=20)
            dp=probe(derivative)
            records.append({"id":ident,"title":title,"source":info["descriptionurl"],"author":author,"license":license,"license_url":meta["LicenseUrl"]["value"],"original_sha256":sha(original),"derivative_sha256":sha(derivative),"bytes":derivative.stat().st_size,"duration_s":float(dp["format"]["duration"]),"audio":any(s["codec_type"]=="audio" for s in dp["streams"]),"status":"candidate_review_only","clinical_use":False,"publication_approved":False,"transform":"VP9/Opus, max 640px, metadata removed"})
            original.unlink()
        except (KeyError,ValueError,IndexError,OSError,subprocess.SubprocessError) as e:
            errors.append({"id":ident,"error":str(e)[:250]})
            for p in out.glob(ident+"*"):p.unlink()
    manifest={"scope":"candidate_documentary_assets_only","records":records,"errors":errors}
    (out/"provenance.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(manifest,ensure_ascii=False))
if __name__=="__main__":run(Path(sys.argv[1]))
