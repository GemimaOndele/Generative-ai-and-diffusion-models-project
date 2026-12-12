"""Public, aggregate-only medical-device vigilance queries.

This is research context, not a local equipment signal or failure probability.
No patient narratives, account details or free-form user query leave the server.
"""
from datetime import datetime, timezone
from threading import Lock
from time import monotonic
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from urllib.error import HTTPError
import json
from .assistant_llm import NoRedirect

QUERIES = {
    "SIM-001": "ventilator",
    "SIM-002": "incubator",
    "SIM-003": "ultrasound",
    "SIM-004": "magnetic resonance",
    "SIM-005": "computed tomography",
    "SIM-006": "infusion pump",
    "SIM-007": "patient monitor",
    "SIM-008": "clinical chemistry analyzer",
}
SOURCE = "https://open.fda.gov/apis/device/event/"
LIMITATION = "Signalements publics par mot-clé; couverture non exhaustive. Ni taux de panne, ni diagnostic, ni données du parc."
_cache = {}
_lock = Lock()

def vigilance(device_id):
    term = QUERIES[device_id]
    with _lock:
        item = _cache.get(device_id)
        if item and monotonic()-item[0] < 3600:
            return dict(item[1], cached=True)
    params = urlencode({"search": 'device.generic_name:"'+term+'"', "count": "event_type.exact"})
    url = "https://api.fda.gov/device/event.json?" + params
    query = Request(url, headers={"Accept":"application/json","User-Agent":"RoboCare-Sentinel/1.0"})
    try:
        with build_opener(NoRedirect()).open(query,timeout=8) as response:
            payload = json.loads(response.read(65537))
        rows = payload["results"]
        if not isinstance(rows,list) or len(rows)>100:
            raise ValueError("invalid result")
        counts = []
        for row in rows:
            name, count = row["term"], row["count"]
            if not isinstance(name,str) or len(name)>80 or type(count) is not int or count<0:
                raise ValueError("invalid count")
            counts.append({"label":name,"count":count})
        result = {"status":"available","counts":counts,"source":SOURCE,"query":term,"scope":"public_aggregate_not_local",
                  "checked_utc":datetime.now(timezone.utc).isoformat(),"limitation":LIMITATION}
        with _lock:
            _cache[device_id] = (monotonic(), result)
        return dict(result,cached=False)
    except HTTPError as exc:
        if exc.code == 404:
            return {"status":"no_results","counts":[],"source":SOURCE,"query":term,"scope":"public_aggregate_not_local",
                    "checked_utc":datetime.now(timezone.utc).isoformat(),"limitation":LIMITATION}
        return {"status":"unavailable","counts":[],"source":SOURCE,"query":term,"scope":"public_aggregate_not_local",
                "checked_utc":datetime.now(timezone.utc).isoformat(),"limitation":LIMITATION}
    except (OSError,ValueError,TypeError,KeyError):
        return {"status":"unavailable","counts":[],"source":SOURCE,"query":term,"scope":"public_aggregate_not_local",
                "checked_utc":datetime.now(timezone.utc).isoformat(),"limitation":LIMITATION}
