"""Preferences scoped to the authenticated synthetic account."""
from threading import Lock
import base64
from .ticket_photo import normalize_ticket_photo

DEFAULT = {"avatar":"","language":"fr-FR","speed":110,"theme":"light","alert_volume":80,"turn_pause":"2000","ui_locale":"fr-FR","notice_level":"all","notice_filter":"all"}
LEGACY = {"avatar","language","speed","theme"}
V5 = LEGACY | {"alert_volume","turn_pause"}

def validate(data):
    if not isinstance(data,dict) or set(data) not in (set(DEFAULT),LEGACY,V5):
        raise ValueError("invalid preferences")
    if data["avatar"] not in ("","✚","⚙","◆") or data["language"] not in ("fr-FR","en-US") or data["theme"] not in ("light","dark"):
        raise ValueError("invalid preferences")
    speed=data["speed"]
    if type(speed) is not int or not 85<=speed<=135 or speed%5:
        raise ValueError("invalid speed")
    if "alert_volume" in data:
        if type(data["alert_volume"]) is not int or not 0<=data["alert_volume"]<=100 or data["turn_pause"] not in ("manual","1200","2000","3500"):
            raise ValueError("invalid sound preferences")
    if "ui_locale" in data:
        if data["ui_locale"] not in ("fr-FR","en-US") or data["notice_level"] not in ("all","priority","silent") or data["notice_filter"] not in ("all","priority"):
            raise ValueError("invalid interface preferences")
    return dict(data)

class Preferences:
    def __init__(self, workflow):
        self.store=getattr(workflow,"store",None) if getattr(workflow,"persistence",None)=="cloud_postgresql" else None
        self.local={}
        self.photos={}
        self.lock=Lock()

    def get(self, identity, durable):
        if self.store is not None and durable:
            with self.store.connection() as db:
                row=db.execute("SELECT avatar,language,speed,theme,alert_volume,turn_pause,ui_locale,notice_level,notice_filter FROM demo_profile_preference WHERE identity=?",(identity,)).fetchone()
            return {"preferences":dict(row) if row else dict(DEFAULT),"persistence":"cloud_postgresql"}
        with self.lock:
            return {"preferences":dict(self.local.get(identity,DEFAULT)),"persistence":"memory_until_restart"}

    def save(self,identity,durable,data):
        data=validate(data)
        if self.store is not None and durable:
            with self.store.connection() as db:
                # Constant allowlisted names; bound values, compatible with older clients.
                columns=[name for name in DEFAULT if name in data]
                fields=",".join(columns)
                placeholders=",".join("?" for _ in range(len(columns)+1))
                updates=",".join(name+"=EXCLUDED."+name for name in columns)
                row=db.execute("INSERT INTO demo_profile_preference (identity,"+fields+") VALUES ("+placeholders+") ON CONFLICT (identity) DO UPDATE SET "+updates+" RETURNING "+",".join(DEFAULT),(identity,*(data[name] for name in columns))).fetchone()
                if row is None:
                    raise OSError("preference write not confirmed")
                result={"preferences":dict(row),"persistence":"cloud_postgresql"}
            return result
        else:
            with self.lock:
                self.local[identity]={**self.local.get(identity,DEFAULT),**data}
                return {"preferences":dict(self.local[identity]),"persistence":"memory_until_restart"}

    def get_photo(self,identity,durable):
        if self.store is not None and durable:
            with self.store.connection() as db:
                row=db.execute("SELECT photo_png FROM demo_profile_preference WHERE identity=?",(identity,)).fetchone()
            payload=bytes(row[0]) if row and row[0] is not None else None
        else:
            with self.lock:
                payload=self.photos.get(identity)
        return {"photo":base64.b64encode(payload).decode("ascii") if payload else None,"persistence":"cloud_postgresql" if self.store is not None and durable else "memory_until_restart"}

    def save_photo(self,identity,durable,encoded):
        if encoded is not None:
            if not isinstance(encoded,str) or len(encoded)>200000:
                raise ValueError("invalid profile image")
            payload=normalize_ticket_photo(encoded)
            # Browser sends a small square crop; enforce it independently.
            import struct
            width,height=struct.unpack_from(">II",payload,16)
            if width>192 or height>192 or len(payload)>150000:
                raise ValueError("profile image too large")
        else:
            payload=None
        if self.store is not None and durable:
            with self.store.connection() as db:
                db.execute("INSERT INTO demo_profile_preference (identity,avatar,language,speed,theme,photo_png) VALUES (?,?,?,?,?,?) ON CONFLICT (identity) DO UPDATE SET photo_png=EXCLUDED.photo_png",(identity,DEFAULT["avatar"],DEFAULT["language"],DEFAULT["speed"],DEFAULT["theme"],payload))
        else:
            with self.lock:
                if payload is None:
                    self.photos.pop(identity,None)
                else:
                    self.photos[identity]=payload
        return {"photo":base64.b64encode(payload).decode("ascii") if payload else None,"persistence":"cloud_postgresql" if self.store is not None and durable else "memory_until_restart"}
