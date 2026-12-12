"""Acquire equipment photographs for visual/license review. Never publish automatically."""
import argparse,hashlib,html,json,re,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from PIL import Image,ImageOps,ImageDraw
from io import BytesIO

SOURCES=[["SIM-001","Draeger evita dura respirator.jpg","CC BY-SA 3.0"],["SIM-002","Incubator 04.jpg","CC BY-SA 4.0"],["SIM-003","Ultrasound machine setup in a clean medical room.jpg","CC BY 2.0"],["SIM-004","MRI 1.5 Tesla.jpg","CC BY-SA 4.0"],["SIM-005","Ct-internals.jpg","CC BY-SA 3.0"],["SIM-006","Infusomat BBraun.jpg","CC BY-SA 4.0"],["SIM-007","PatientMonitor-1.jpg","CC BY-SA 4.0"],["SIM-008","Cobas machine.jpg","CC0"]]
UA="RoboCare-Sentinel-ECE-Research/1.0 (documentary equipment photographs)"
def read(url,limit):
    # A single bounded retry for transient server errors. Respect Retry-After
    # and do not retry an explicit rate limit when the wait exceeds our budget.
    for attempt in range(2):
        try:
            with urlopen(Request(url,headers={"User-Agent":UA}),timeout=20) as f:
                if urlsplit(f.geturl()).scheme!="https" or urlsplit(f.geturl()).hostname not in ("commons.wikimedia.org","upload.wikimedia.org"):
                    raise ValueError("unexpected source host")
                b=f.read(limit+1)
            if len(b)>limit: raise ValueError("size exceeds limit")
            return b
        except HTTPError as exc:
            raw_wait=exc.headers.get("Retry-After")
            if attempt or exc.code not in {429,502,503,504} or (raw_wait is not None and (not raw_wait.isdecimal() or int(raw_wait)>8)):
                raise
            time.sleep(max(2,int(raw_wait or "2")))
    raise RuntimeError("unreachable")
def plain(s):
    return html.unescape(re.sub(r"<[^>]*>","",s)).strip()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--missing-only",action="store_true");a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    records=[];errors=[];attempted=0;sheet=Image.new("RGB",(960,800),"white");draw=ImageDraw.Draw(sheet)
    for i,(ident,name,expected) in enumerate(SOURCES):
        if a.missing_only and (Path(__file__).resolve().parents[1]/"src"/"rcs"/"ui"/"media"/(ident+".jpg")).is_file():
            continue
        attempted+=1
        x=(i%4)*240;y=(i//4)*400
        draw.text((x+8,y+8),ident,fill="black")
        try:
            meta_url="https://commons.wikimedia.org/w/api.php?"+urlencode({"action":"query","titles":"File:"+name,"prop":"imageinfo","iiprop":"url|size|sha1|mime|extmetadata","format":"json","formatversion":"2"})
            info=json.loads(read(meta_url,1_000_000))["query"]["pages"][0]["imageinfo"][0]
            m=info["extmetadata"];license=m["LicenseShortName"]["value"]
            if license!=expected and not(expected=="CC0" and license in {"CC0","CC0 1.0"}):raise ValueError("unexpected license: "+license)
            url=info["url"]
            if urlsplit(url).scheme!="https" or urlsplit(url).hostname!="upload.wikimedia.org":raise ValueError("unexpected image URL")
            raw=read(url,15_000_000)
            sha1=hashlib.sha1(raw).hexdigest();reported=info["sha1"]
            if len(reported)!=40:reported=f"{int(reported,36):040x}"
            if len(raw)!=info["size"] or sha1!=reported:raise ValueError("integrity mismatch")
            image=ImageOps.exif_transpose(Image.open(BytesIO(raw))).convert("RGB")
            image.thumbnail((1000,1000));out=a.out/(ident+".jpg")
            image.save(out,"JPEG",quality=88,optimize=True)
            small=image.copy();small.thumbnail((224,350));sheet.paste(small,(x+(240-small.width)//2,y+30))
            records.append({"id":ident,"source":info["descriptionurl"],"author":plain(m.get("Artist",{}).get("value","ND")),"license":license,"license_url":m.get("LicenseUrl",{}).get("value","https://creativecommons.org/publicdomain/zero/1.0/"),"original_sha256":hashlib.sha256(raw).hexdigest(),"derivative_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"derivative_bytes":out.stat().st_size,"changes":"orientation EXIF appliquée, redimensionnement, JPEG, métadonnées retirées","publication_authorized":False})
        except (ValueError,KeyError,IndexError,OSError) as exc:
            errors.append({"id":ident,"error":str(exc)});draw.text((x+8,y+35),"NON ACQUIS",fill="black")
    sheet.save(a.out/"contact.jpg")
    (a.out/"provenance.json").write_text(json.dumps({"items":records,"errors":errors,"scope":"private_review_only"},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"acquired":len(records),"errors":errors},ensure_ascii=False))
    if attempted and not records: raise SystemExit(1)
if __name__=="__main__":main()
