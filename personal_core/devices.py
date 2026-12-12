"""Operator-owned device directory. It does not discover or connect to hosts."""
import argparse
import json
import re
import uuid
from .store import Store

KINDS=("windows","mac","linux","router","other")
LABEL=re.compile(r"[\w .-]{1,80}\Z",re.UNICODE)
ALIAS=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}\Z")

class Devices:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS devices(
                id TEXT PRIMARY KEY, label TEXT NOT NULL UNIQUE COLLATE NOCASE,
                kind TEXT NOT NULL, ssh_alias TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    def add(self,label,kind,ssh_alias=None):
        if not isinstance(label,str) or not LABEL.fullmatch(label) or not label.strip(): raise ValueError("Invalid label")
        if kind not in KINDS: raise ValueError("Invalid device kind")
        if ssh_alias is not None and (not isinstance(ssh_alias,str) or not ALIAS.fullmatch(ssh_alias)): raise ValueError("Use a trusted SSH config alias")
        ident=uuid.uuid4().hex
        with self.store.connect() as db:
            db.execute("INSERT INTO devices(id,label,kind,ssh_alias) VALUES(?,?,?,?)",(ident,label.strip(),kind,ssh_alias))
        return ident
    def list(self):
        with self.store.connect() as db:
            return [dict(row) for row in db.execute("SELECT id,label,kind,ssh_alias FROM devices ORDER BY label COLLATE NOCASE LIMIT 500")]
    def remove(self,ident):
        with self.store.connect() as db:
            return db.execute("DELETE FROM devices WHERE id=?",(ident,)).rowcount==1

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--db",required=True)
    s=p.add_subparsers(dest="action",required=True); s.add_parser("list")
    a=s.add_parser("add"); a.add_argument("label"); a.add_argument("kind",choices=KINDS); a.add_argument("--ssh-alias")
    r=s.add_parser("remove"); r.add_argument("id")
    x=p.parse_args(); d=Devices(Store(x.db))
    result=d.list() if x.action=="list" else ({"id":d.add(x.label,x.kind,x.ssh_alias)} if x.action=="add" else {"deleted":d.remove(x.id)})
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
