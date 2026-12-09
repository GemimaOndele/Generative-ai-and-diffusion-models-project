"""Bounded identity state for the private synthetic preview.

Only credential digests, salted password hashes and absolute expirations.
Initial named accounts remain configured by the operator. A revision check
prevents an overlapping instance from overwriting newer security state.
"""
import json
import sqlite3

class IdentityState:
    def __init__(self,store):
        self.store=store
        self.load()

    def load(self):
        with self.store.connection() as db:
            row=db.execute("SELECT revision,payload FROM demo_identity_state WHERE singleton=1").fetchone()
        if row is None:
            raise ValueError("identity migration missing")
        data=json.loads(row[1])
        if not isinstance(data,dict):
            raise ValueError("invalid identity state")
        return row[0],data

    def save(self,revision,data):
        payload=json.dumps(data,ensure_ascii=True,separators=(",",":"),sort_keys=True)
        if len(payload)>262144:
            raise ValueError("identity capacity exceeded")
        with self.store.connection() as db:
            cursor=db.execute("UPDATE demo_identity_state SET revision=revision+1,payload=? WHERE singleton=1 AND revision=?",(payload,revision))
            if cursor.rowcount!=1:
                raise sqlite3.OperationalError("identity revision conflict")
