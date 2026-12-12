"""Operator-only backup of known Personal Core local state, not Astra host settings."""
import argparse
from contextlib import closing
import hashlib
import json
import os
import shutil
import sqlite3
from datetime import datetime,timezone
from pathlib import Path
from . import __version__
from .maintenance import backup
from .profile import config_dir,load

LEGACY_DATABASES=("core.sqlite3","checkpoints.sqlite3","apps.sqlite3","music.sqlite3","adaptation.sqlite3","activity.sqlite3")
DATABASES=(*LEGACY_DATABASES,"handoffs.sqlite3")
FILES=(*DATABASES,"profile.json")
LEGACY_FILES=(*LEGACY_DATABASES,"profile.json")
MANIFEST="backup-manifest.json"

def _digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def _record(path):
    return {"name":path.name,"bytes":path.stat().st_size,"sha256":_digest(path)}

def verify_state(folder):
    folder=Path(folder).expanduser()
    if folder.is_symlink() or not folder.is_dir():raise ValueError("Invalid backup folder")
    manifest=folder/MANIFEST
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>32768:
        raise ValueError("Missing or invalid backup manifest")
    data=json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data,dict) or type(data.get("format")) is not int or data["format"] not in (1,2) or data.get("plugin_id")!="astra-personal-core":
        raise ValueError("Unknown backup format")
    expected_files=LEGACY_FILES if data["format"]==1 else FILES
    entries=data.get("files");missing=data.get("missing")
    if not isinstance(entries,list) or not isinstance(missing,list) or any(not isinstance(x,str) or x not in expected_files for x in missing):
        raise ValueError("Invalid backup index")
    seen=set()
    for entry in entries:
        if not isinstance(entry,dict) or entry.get("name") not in expected_files or entry["name"] in seen:
            raise ValueError("Invalid backup entry")
        name=entry["name"];seen.add(name);path=folder/name
        if path.is_symlink() or not path.is_file() or _record(path)!=entry:
            raise ValueError("Backup file changed: "+name)
        if name in DATABASES:
            with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
                if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("Invalid database: "+name)
        else:load(path)
    if seen.intersection(missing) or seen.union(missing)!=set(expected_files) or len(missing)!=len(set(missing)):
        raise ValueError("Incomplete backup index")
    if {p.name for p in folder.iterdir()}!=seen|{MANIFEST}:
        raise ValueError("Unexpected backup files")
    return {"status":"verified","files":len(seen),"missing":missing,"source_version":data.get("source_version"),
            "format":data["format"],"not_in_backup_format":sorted(set(FILES)-set(expected_files)),
            "host_settings_included":False,"restored":False,"cross_database_atomic":False}

def backup_state(destination,*,source=None,confirmed=False):
    if confirmed is not True:raise PermissionError("Confirm Astra and other Personal Core writers are closed")
    root=Path(config_dir() if source is None else source).expanduser()
    dest=Path(destination).expanduser()
    if root.is_symlink() or not root.is_dir():raise ValueError("Personal Core data folder unavailable")
    if dest.resolve()==root.resolve() or root.resolve().is_relative_to(dest.resolve()):
        raise ValueError("Choose a separate new backup directory")
    # Exclusive directory creation prevents overwriting a previous backup.
    dest.mkdir(mode=0o700,parents=False,exist_ok=False)
    try:
        entries=[];missing=[]
        for name in FILES:
            src=root/name
            if src.is_symlink():raise ValueError("Unexpected linked state file: "+name)
            if not src.exists():missing.append(name);continue
            if not src.is_file():raise ValueError("Unexpected state file: "+name)
            target=dest/name
            if name in DATABASES:
                backup(src,target)
                if name=="handoffs.sqlite3":
                    # One-time authorizations must not be reactivated by restoring a backup.
                    # The original database is untouched. Historical metadata is retained.
                    with closing(sqlite3.connect(target)) as db:
                        db.execute("PRAGMA secure_delete=ON")
                        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='handoffs'").fetchone():
                            db.execute("UPDATE handoffs SET state='revoked',body='' WHERE state IN ('draft','approved')")
                        db.commit()
            else:
                load(src)
                fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,"wb") as stream:stream.write(src.read_bytes())
                load(target)
            entries.append(_record(target))
        if not entries:raise ValueError("No Personal Core state to back up")
        manifest={"format":2,"plugin_id":"astra-personal-core","source_version":__version__,
                  "created_at_utc":datetime.now(timezone.utc).isoformat(),"files":entries,"missing":missing}
        fd=os.open(dest/MANIFEST,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as stream:json.dump(manifest,stream,indent=2)
        return {**verify_state(dest),"folder":str(dest),"host_closed_by_operator":True,"handoff_authorizations_copied":False}
    except BaseException:
        shutil.rmtree(dest)
        raise

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    b=sub.add_parser("backup");b.add_argument("destination");b.add_argument("--astra-closed",action="store_true")
    v=sub.add_parser("verify");v.add_argument("folder")
    args=parser.parse_args()
    try:
        result=backup_state(args.destination,confirmed=args.astra_closed) if args.action=="backup" else verify_state(args.folder)
    except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
        parser.exit(1,"Backup unavailable: "+str(exc)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
