"""Preferences scoped to the authenticated synthetic account."""
from threading import Lock

DEFAULT = {"avatar":"","language":"fr-FR","speed":110,"theme":"light"}

def validate(data):
    if not isinstance(data,dict) or set(data)!=set(DEFAULT):
        raise ValueError("invalid preferences")
    if data["avatar"] not in ("","✚","⚙","◆") or data["language"] not in ("fr-FR","en-US") or data["theme"] not in ("light","dark"):
        raise ValueError("invalid preferences")
    speed=data["speed"]
    if type(speed) is not int or not 85<=speed<=135 or speed%5:
        raise ValueError("invalid speed")
    return dict(data)

class Preferences:
    def __init__(self, workflow):
        self.store=getattr(workflow,"store",None) if getattr(workflow,"persistence",None)=="cloud_postgresql" else None
        self.local={}
        self.lock=Lock()

    def get(self, identity, durable):
        if self.store is not None and durable:
            with self.store.connection() as db:
                row=db.execute("SELECT avatar,language,speed,theme FROM demo_profile_preference WHERE identity=?",(identity,)).fetchone()
            return {"preferences":dict(row) if row else dict(DEFAULT),"persistence":"cloud_postgresql"}
        with self.lock:
            return {"preferences":dict(self.local.get(identity,DEFAULT)),"persistence":"memory_until_restart"}

    def save(self,identity,durable,data):
        data=validate(data)
        if self.store is not None and durable:
            with self.store.connection() as db:
                db.execute("INSERT INTO demo_profile_preference (identity,avatar,language,speed,theme) VALUES (?,?,?,?,?) ON CONFLICT (identity) DO UPDATE SET avatar=EXCLUDED.avatar,language=EXCLUDED.language,speed=EXCLUDED.speed,theme=EXCLUDED.theme",(identity,data["avatar"],data["language"],data["speed"],data["theme"]))
        else:
            with self.lock:
                self.local[identity]=data
        return self.get(identity,durable)
