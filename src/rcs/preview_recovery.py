"""Offline recovery of the two synthetic preview databases.

Stop the preview before copying either database: there is no cross-database
transaction. Use private directories outside Git and never publish snapshots.
This is not remote durable storage, encrypted backup, or identity recovery.
"""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3

FILES=("rcs_synthetic_workflow_v1.sqlite","rcs_inventory_demo.sqlite")

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        while chunk:=stream.read(1024*1024):
            h.update(chunk)
    return h.hexdigest()

def validate(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular private database")
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("database integrity failed")
        tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected={"demo_meta","demo_resource","demo_event"} if path.name==FILES[0] else {"stock_item","stock_request","stock_line","stock_event"}
        if not expected<=tables:
            raise ValueError("unexpected database schema")

def new_directory(path):
    path=Path(path)
    path.mkdir(mode=0o700,parents=False,exist_ok=False)
    return path

def snapshot(source,destination):
    source=Path(source)
    if source.is_symlink() or not source.is_dir():
        raise ValueError("source directory required")
    for name in FILES:
        validate(source/name)
    destination=new_directory(destination)
    try:
        entries={}
        for name in FILES:
            target=destination/name
            with closing(sqlite3.connect((source/name).resolve().as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(target)) as dst:
                src.backup(dst)
            target.chmod(0o600)
            validate(target)
            entries[name]={"sha256":sha(target),"bytes":target.stat().st_size}
        manifest={"schema":1,"scope":"synthetic_preview_offline_backup","databases":entries,
                  "excluded":["identities","sessions","secrets","browser_preferences","external_media"]}
        path=destination/"manifest.json"
        path.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
        path.chmod(0o600)
        return manifest
    except Exception:
        shutil.rmtree(destination)
        raise

def restore(source,destination):
    source=Path(source)
    manifest_path=source/"manifest.json"
    if source.is_symlink() or manifest_path.is_symlink() or manifest_path.stat().st_size>16384:
        raise ValueError("invalid private manifest")
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema")!=1 or manifest.get("scope")!="synthetic_preview_offline_backup" or set(manifest.get("databases",{}))!=set(FILES):
        raise ValueError("invalid manifest")
    for name in FILES:
        path=source/name
        validate(path)
        if manifest["databases"][name]!={"sha256":sha(path),"bytes":path.stat().st_size}:
            raise ValueError("snapshot hash mismatch")
    destination=new_directory(destination)
    try:
        for name in FILES:
            shutil.copyfile(source/name,destination/name)
            (destination/name).chmod(0o600)
            validate(destination/name)
            if sha(destination/name)!=manifest["databases"][name]["sha256"]:
                raise ValueError("restored copy mismatch")
        return {"scope":"synthetic_preview_local_restore","restored":list(FILES)}
    except Exception:
        shutil.rmtree(destination)
        raise

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["snapshot","restore"])
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--offline-confirmed",action="store_true",required=True)
    args=parser.parse_args()
    result=(snapshot if args.operation=="snapshot" else restore)(args.source,args.destination)
    print(json.dumps(result,indent=2))
