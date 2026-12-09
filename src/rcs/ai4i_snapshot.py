"""Read the pinned public AI4I CSV. No upload, network, or clinical interpretation."""
import csv
import hashlib
import io
import math
from pathlib import Path

SHA256 = "dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e"
FIELDS = ("Air temperature [K]", "Process temperature [K]", "Rotational speed [rpm]", "Torque [Nm]", "Tool wear [min]")
URL = "https://archive.ics.uci.edu/dataset/601/ai4i"

def read_ai4i_snapshot(path):
    with Path(path).open("rb") as f:
        data = f.read(2_000_001)
    if len(data) > 2_000_000 or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("unapproved AI4I content")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    if len(rows) != 10000:
        raise ValueError("unexpected row count")
    values = {k: [] for k in FIELDS}
    samples = []
    failures = 0
    for i, row in enumerate(rows):
        if row["Machine failure"] not in ("0", "1"):
            raise ValueError("invalid label")
        failures += int(row["Machine failure"])
        parsed = {k: float(row[k]) for k in FIELDS}
        if not all(math.isfinite(v) for v in parsed.values()):
            raise ValueError("invalid measurement")
        for k, v in parsed.items():
            values[k].append(v)
        if i < 12:
            samples.append({"record_id":i+1, "type":row["Type"], "measurements":parsed})
    return {"source":"AI4I 2020", "source_url":URL, "attribution":"Stephan Matzka (2020), AI4I 2020 Predictive Maintenance Dataset, UCI, DOI 10.24432/C5HS5C", "license":"CC BY 4.0", "sha256":SHA256,
            "scope":"industrial_synthetic_non_medical", "temporal":False, "rows":len(rows),
            "failure_labels":failures, "statistics":{k:{"min":min(v),"max":max(v),"mean":sum(v)/len(v)} for k,v in values.items()},
            "samples":samples, "actions":[]}

# The public UCI teaching dataset is deliberately pinned, rather than silently
# ingesting new upstream versions. No account data is sent to the source.
ARCHIVE_URL = "https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip"
ARCHIVE_LIMIT = 2_000_000

def install_ai4i_archive(archive, destination):
    import os
    import tempfile
    import zipfile
    if not isinstance(archive, bytes) or len(archive)>ARCHIVE_LIMIT:
        raise ValueError("AI4I archive size")
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            entries=[i for i in z.infolist() if i.filename=="ai4i2020.csv"]
            if len(entries)!=1 or not 1<=entries[0].file_size<=2_000_000:
                raise ValueError("AI4I archive entry")
            with z.open(entries[0]) as f:
                data=f.read(2_000_001)
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as exc:
        raise ValueError("AI4I archive format") from exc
    if len(data)>2_000_000 or hashlib.sha256(data).hexdigest()!=SHA256:
        raise ValueError("unapproved AI4I content")
    dest=Path(destination)
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".ai4i-",dir=dest.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data)
        snapshot=read_ai4i_snapshot(tmp)
        os.replace(tmp,dest)
        return snapshot
    finally:
        Path(tmp).unlink(missing_ok=True)

def acquire_ai4i_snapshot(destination, timeout=12):
    from urllib.parse import urlparse
    from urllib.request import build_opener, HTTPRedirectHandler, Request
    dest=Path(destination)
    if dest.exists():
        return read_ai4i_snapshot(dest)
    class UciRedirect(HTTPRedirectHandler):
        max_redirections=2
        max_repeats=1
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            uri=urlparse(newurl)
            if uri.scheme!="https" or uri.hostname!="archive.ics.uci.edu" or uri.username or uri.password or uri.port not in (None,443):
                raise ValueError("unexpected AI4I source redirect")
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    opener=build_opener(UciRedirect)
    request=Request(ARCHIVE_URL,headers={"User-Agent":"RoboCare-Sentinel-Academic/1.0"})
    with opener.open(request,timeout=timeout) as response:
        archive=response.read(ARCHIVE_LIMIT+1)
    return install_ai4i_archive(archive,dest)
