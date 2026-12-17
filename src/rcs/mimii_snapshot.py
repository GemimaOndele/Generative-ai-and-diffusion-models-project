"""Pinned MIMII teaching-subset recordings; local research only, no medical inference."""
import base64
import hashlib
import io
import json
import math
import struct
import wave
from pathlib import Path

EXPECTED={"normal":"b11f0108f9f0a8fd7cae63ad030fecc3adcd06b0a1b99e9bb681f640aeabeb79",
          "anomaly":"2c6d869dce0e9e354c4b8c0c355a2d07dd1ba2c29b7b65cf8c6597e2020ceb93"}

def read_mimii_samples(path=None):
    path=Path(path) if path is not None else Path(__file__).with_name("mimii_samples.json")
    with path.open("rb") as f:
        data=f.read(1_000_001)
    if len(data)>1_000_000:
        raise ValueError("unexpected archive size")
    record=json.loads(data)
    if record.get("scope")!="industrial_fan_non_medical" or record.get("license")!="CC BY-SA 4.0":
        raise ValueError("unexpected scope or license")
    if len(record["samples"])!=2 or {s["condition"] for s in record["samples"]}!=set(EXPECTED):
        raise ValueError("unexpected recordings")
    for s in record["samples"]:
        raw=base64.b64decode(s["base64"],validate=True)
        if hashlib.sha256(raw).hexdigest()!=EXPECTED[s["condition"]] or s["sha256"]!=EXPECTED[s["condition"]] or len(raw)!=320044:
            raise ValueError("MIMII integrity failure")
        with wave.open(io.BytesIO(raw),"rb") as audio:
            if (audio.getnchannels(),audio.getsampwidth(),audio.getframerate(),audio.getnframes())!=(1,2,16000,160000):
                raise ValueError("unexpected audio format")
            samples=struct.unpack("<160000h",audio.readframes(160000))
        rms=math.sqrt(sum((x/32768)**2 for x in samples)/len(samples))
        peak=max(abs(x/32768) for x in samples)
        if not math.isclose(rms,s["rms"],rel_tol=1e-10) or not math.isclose(peak,s["peak"],rel_tol=1e-10):
            raise ValueError("audio metrics integrity failure")
    return record
