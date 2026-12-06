"""Fetch only two named public Commons equipment media into a private review directory.
The files are never committed or published automatically. API metadata is evidence,
not a substitute for review of visual content, sound, and redistribution rights.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen

SOURCES=[
    ("CT-VID-01","File:CT-Rotation.ogv","Hellerhoff with R. Markwitz","CC BY-SA 3.0","c5e1603b8206dac67d48af63f2d01fbdb35f6131"),
    ("MRI-PHANTOM-01","File:Motion Phantom in Head Coil of MR Scanner.ogv","Biomedizinische NMR Forschungs GmbH","CC BY-SA 3.0",None),
]
UA="RoboCare-Sentinel-ECE-Research/1.0 (academic equipment media review)"
def request(url,limit):
    with urlopen(Request(url,headers={"User-Agent":UA}),timeout=45) as r:
        if urlsplit(r.geturl()).hostname not in ("commons.wikimedia.org","upload.wikimedia.org"):
            raise ValueError("Unexpected media host")
        data=r.read(limit+1)
    if len(data)>limit:
        raise ValueError("Source exceeds review limit")
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    report=[]
    for ident,title,author,license,pinned in SOURCES:
        url="https://commons.wikimedia.org/w/api.php?"+urlencode({"action":"query","titles":title,"prop":"imageinfo","iiprop":"url|size|sha1|mime|extmetadata","format":"json","formatversion":"2"})
        data=json.loads(request(url,1_000_000))
        page=data["query"]["pages"][0]
        if page["title"]!=title:
            raise ValueError("Unexpected title")
        info=page["imageinfo"][0]
        meta=info["extmetadata"]
        if meta["LicenseShortName"]["value"]!=license:
            raise ValueError("Unexpected license")
        source=info["url"]
        if urlsplit(source).scheme!="https" or urlsplit(source).hostname!="upload.wikimedia.org":
            raise ValueError("Unexpected media URL")
        raw=request(source,10_000_000)
        sha1=hashlib.sha1(raw).hexdigest()
        api_sha1=f'{int(info["sha1"],36):040x}' if len(info["sha1"])!=40 else info["sha1"]
        if len(raw)!=info["size"] or sha1!=api_sha1 or (pinned and sha1!=pinned):
            raise ValueError("Media integrity mismatch")
        if not raw.startswith(b"OggS"):
            raise ValueError("Unexpected media format")
        original=args.out/(ident+".ogv")
        original.write_bytes(raw)
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(original)],text=True))
        videos=[s for s in probe["streams"] if s.get("codec_type")=="video"]
        audios=[s for s in probe["streams"] if s.get("codec_type")=="audio"]
        if not videos: raise ValueError("Missing video track")
        duration=float(probe["format"]["duration"])
        # Derivative for compatible browser playback; retain native audio if present.
        target=args.out/(ident+".webm")
        cmd=["ffmpeg","-v","error","-xerror","-y","-i",str(original),"-map","0:v:0","-c:v","libvpx-vp9","-b:v","0","-crf","34","-vf","scale=-2:480"]
        cmd+=(["-map","0:a:0","-c:a","libopus","-b:a","64k"] if audios else ["-an"])
        subprocess.run(cmd+[str(target)],check=True)
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(target),"-f","null","-"],check=True)
        # One frame each second; inspect for identifiable people and clinical data.
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(target),"-vf","fps=1,scale=160:-2,tile=8x12","-frames:v","1",str(args.out/(ident+"-contact.jpg"))],check=True)
        report.append({"id":ident,"title":title,"author":author,"license":license,"license_url":"https://creativecommons.org/licenses/by-sa/3.0/","source":info["descriptionurl"],"original_url":source,"sha1":sha1,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"duration":duration,"audio_tracks":len(audios),"video_tracks":len(videos),"derivative_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"derivative_bytes":target.stat().st_size,"changes":"Transcode VP9/Opus, resize to 480p; original audio retained if present, no audio added","content_review_complete":False,"publication_authorized":False})
    (args.out/"provenance.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
