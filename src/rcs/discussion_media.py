"""Small private attachments for the academic demo; no external upload or inference."""
import base64
import hashlib
from .ticket_photo import normalize_ticket_photo

LIMIT=2_000_000
TOTAL_LIMIT=20_000_000
BODY_LIMIT=2_800_000
TYPES={"image/png":"image","audio/wav":"audio","audio/webm":"audio",
       "audio/ogg":"audio","audio/mp4":"audio","video/webm":"video","video/mp4":"video"}

def validate_media(obj):
    if not isinstance(obj,dict) or set(obj)!={"mime","base64"} or obj["mime"] not in TYPES or not isinstance(obj["base64"],str):
        raise ValueError("invalid media")
    mime=obj["mime"]
    if len(obj["base64"])>4*((LIMIT+2)//3):
        raise ValueError("media size")
    raw=base64.b64decode(obj["base64"],validate=True)
    if not 16<=len(raw)<=LIMIT:
        raise ValueError("media size")
    if mime=="image/png":
        raw=normalize_ticket_photo(obj["base64"])
    elif mime=="audio/wav":
        if raw[:4]!=b"RIFF" or raw[8:12]!=b"WAVE":
            raise ValueError("invalid WAV")
    elif mime.endswith("/webm"):
        if raw[:4]!=b"\x1a\x45\xdf\xa3":
            raise ValueError("invalid WebM")
    elif mime=="audio/ogg":
        if not raw.startswith(b"OggS"):
            raise ValueError("invalid Ogg")
    elif mime.endswith("/mp4"):
        if raw[4:8]!=b"ftyp":
            raise ValueError("invalid MP4")
    return mime,raw

def metadata(mime,raw):
    return {"mime":mime,"kind":TYPES[mime],"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def encoded(mime,raw):
    return dict(metadata(mime,raw),base64=base64.b64encode(raw).decode("ascii"))
