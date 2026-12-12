"""Operator-only maintenance: consistent backup and explicit task reconciliation."""
import argparse
import json
import os
import sqlite3
from pathlib import Path
from .store import Store,SCOPES

def backup(source,destination):
    source=Path(source).expanduser().resolve(strict=True)
    dest=Path(destination).expanduser()
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    os.close(fd)
    try:
        src=sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)
        try:
            dst=sqlite3.connect(dest)
            try:
                src.backup(dst)
                if dst.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                    raise RuntimeError("Backup integrity failed")
            finally:
                dst.close()
        finally:
            src.close()
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    return {"status":"verified","bytes":dest.stat().st_size}

def interrupted(store,scope):
    if scope not in SCOPES: raise ValueError("Invalid scope")
    with store.connect() as db:
        return [dict(row) for row in db.execute("SELECT id,tool,state,created_at FROM tasks WHERE scope=? AND state IN ('running','uncertain') ORDER BY created_at DESC LIMIT 100",(scope,))]

def mark_uncertain(store,scope,ident,operator_confirmed=False):
    if not operator_confirmed: raise PermissionError("Confirm worker is stopped first")
    store.transition(scope,ident,"running","uncertain",{"reason":"operator confirmed worker stopped"})
    return store.task(scope,ident)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    s=p.add_subparsers(dest="action",required=True)
    b=s.add_parser("backup"); b.add_argument("destination")
    q=s.add_parser("interrupted"); q.add_argument("scope",choices=SCOPES)
    m=s.add_parser("mark-uncertain"); m.add_argument("scope",choices=SCOPES); m.add_argument("id"); m.add_argument("--worker-stopped",action="store_true")
    a=p.parse_args()
    if a.action=="backup": result=backup(a.db,a.destination)
    else:
        if not Path(a.db).expanduser().is_file(): p.error("Database not found")
        store=Store(a.db)
        result=interrupted(store,a.scope) if a.action=="interrupted" else mark_uncertain(store,a.scope,a.id,a.worker_stopped)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
