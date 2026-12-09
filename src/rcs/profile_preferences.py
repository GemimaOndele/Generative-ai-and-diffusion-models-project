"""Preferences scoped to the authenticated synthetic account."""
from threading import Lock

DEFAULT = {"avatar":"","language":"fr-FR","speed":110,"theme":"light","alert_volume":80,"turn_pause":"2000"}
LEGACY = {"avatar","language","speed","theme"}

def validate(data):
    if not isinstance(data,dict) or set(data) not in (set(DEFAULT),LEGACY):
        raise ValueError("invalid preferences")
    if data["avatar"] not in ("","✚","⚙","◆") or data["language"] not in ("fr-FR","en-US") or data["theme"] not in ("light","dark"):
        raise ValueError("invalid preferences")
    speed=data["speed"]
    if type(speed) is not int or not 85<=speed<=135 or speed%5:
        raise ValueError("invalid speed")
    if set(data)==set(DEFAULT):
        if type(data["alert_volume"]) is not int or not 0<=data["alert_volume"]<=100 or data["turn_pause"] not in ("manual","1200","2000","3500"):
            raise ValueError("invalid sound preferences")
    return dict(data)

class Preferences:
    def __init__(self, workflow):
        self.store=getattr(workflow,"store",None) if getattr(workflow,"persistence",None)=="cloud_postgresql" else None
        self.local={}
        self.lock=Lock()

    def get(self, identity, durable):
        if self.store is not None and durable:
            with self.store.connection() as db:
                row=db.execute("SELECT avatar,language,speed,theme,alert_volume,turn_pause FROM demo_profile_preference WHERE identity=?",(identity,)).fetchone()
            return {"preferences":dict(row) if row else dict(DEFAULT),"persistence":"cloud_postgresql"}
        with self.lock:
            return {"preferences":dict(self.local.get(identity,DEFAULT)),"persistence":"memory_until_restart"}

    def save(self,identity,durable,data):
        data=validate(data)
        if self.store is not None and durable:
            with self.store.connection() as db:
                if set(data)==LEGACY:
                    db.execute("INSERT INTO demo_profile_preference (identity,avatar,language,speed,theme) VALUES (?,?,?,?,?) ON CONFLICT (identity) DO UPDATE SET avatar=EXCLUDED.avatar,language=EXCLUDED.language,speed=EXCLUDED.speed,theme=EXCLUDED.theme",(identity,data["avatar"],data["language"],data["speed"],data["theme"]))
                else:
                    db.execute("INSERT INTO demo_profile_preference (identity,avatar,language,speed,theme,alert_volume,turn_pause) VALUES (?,?,?,?,?,?,?) ON CONFLICT (identity) DO UPDATE SET avatar=EXCLUDED.avatar,language=EXCLUDED.language,speed=EXCLUDED.speed,theme=EXCLUDED.theme,alert_volume=EXCLUDED.alert_volume,turn_pause=EXCLUDED.turn_pause",(identity,data["avatar"],data["language"],data["speed"],data["theme"],data["alert_volume"],data["turn_pause"]))
        else:
            with self.lock:
                self.local[identity]={**self.local.get(identity,DEFAULT),**data}
        return self.get(identity,durable)
