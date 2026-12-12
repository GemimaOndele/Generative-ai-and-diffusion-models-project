"""Explicit public bibliographic search; no automatic export of workspace data."""
import json
import re
from urllib.parse import urlencode, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import URLError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def search(query):
    if not isinstance(query,str) or not 1<=len(query.strip())<=120 or any(ord(c)<32 for c in query) or "@" in query or "http://" in query.lower() or "https://" in query.lower():
        raise ValueError("use public research keywords only")
    query=query.strip()
    url="https://api.crossref.org/works?"+urlencode({"query.bibliographic":query,"rows":5,"select":"DOI,title,published,type,publisher"})
    req=Request(url,headers={"Accept":"application/json","User-Agent":"RoboCare-Sentinel-academic-preview/1.0"})
    try:
        with build_opener(NoRedirect()).open(req,timeout=10) as response:
            raw=response.read(524289)
        if len(raw)>524288:raise OSError("response limit")
        obj=json.loads(raw)
        items=obj["message"]["items"]
        results=[]
        for item in items[:5]:
            doi=item.get("DOI","")
            title=item.get("title",[])
            if not isinstance(doi,str) or not re.fullmatch(r"10\.\d{4,9}/[^\s<>]{1,250}",doi) or not isinstance(title,list) or not title or not isinstance(title[0],str):continue
            dates=item.get("published",{}).get("date-parts",[])
            year=dates[0][0] if dates and dates[0] and type(dates[0][0]) is int else None
            results.append({"title":title[0][:400],"year":year,"doi":doi,"url":"https://doi.org/"+quote(doi,safe="/")})
        return {"source":"Crossref","scope":"public_bibliographic_metadata","results":results,"clinical_advice":False}
    except (URLError,TimeoutError,KeyError,TypeError,json.JSONDecodeError):
        raise OSError("research source unavailable") from None
