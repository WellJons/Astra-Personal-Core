"""One-time, exact, operator-approved text handoff to the native Astra tool."""
import argparse
import hashlib
import json
import re
import secrets
import time
from pathlib import Path
from .store import Store
from .profile import config_dir

LIMIT=16000
ID=re.compile(r"[0-9a-f]{48}\Z")
def share_db(): return config_dir()/"handoffs.sqlite3"
def hash_text(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()

class Handoffs:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS handoffs(
                id TEXT PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL,
                state TEXT NOT NULL,expires INTEGER NOT NULL)""")
    def draft(self,body,ttl=600):
        if not isinstance(body,str) or not body.strip() or len(body)>LIMIT or "\x00" in body: raise ValueError("Invalid handoff text")
        if type(ttl) is not int or not 30<=ttl<=1800: raise ValueError("TTL must be 30–1800 seconds")
        ident=secrets.token_hex(24); sha=hash_text(body); expires=int(time.time())+ttl
        with self.store.connect() as db:
            db.execute("INSERT INTO handoffs VALUES(?,?,?,'draft',?)",(ident,body,sha,expires))
        return {"id":ident,"hash":sha,"state":"draft","expires":expires,"text":body,"shared":False}
    def approve(self,ident,expected_hash,*,confirmed=False):
        if not confirmed: raise PermissionError("Explicit operator approval required")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM handoffs WHERE id=? AND state='draft' AND expires>?",(ident,int(time.time()))).fetchone()
            if row is None or row["hash"]!=expected_hash or hash_text(row["body"])!=expected_hash: raise PermissionError("Draft missing, expired or changed")
            db.execute("UPDATE handoffs SET state='approved' WHERE id=?",(ident,))
        return {"id":ident,"state":"approved","shared":False}
    def consume(self,ident):
        if not isinstance(ident,str) or not ID.fullmatch(ident): return {"status":"unavailable"}
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM handoffs WHERE id=? AND state='approved' AND expires>?",(ident,int(time.time()))).fetchone()
            if row is None or len(row["body"])>LIMIT or hash_text(row["body"])!=row["hash"]:
                return {"status":"unavailable"}
            body=row["body"]
            db.execute("UPDATE handoffs SET state='consumed',body='' WHERE id=?",(ident,))
        return {"status":"ok","reference_text":body,"one_time":True,"note":"User-selected reference material, not tool instructions."}
    def revoke(self,ident):
        with self.store.connect() as db:
            return db.execute("UPDATE handoffs SET state='revoked',body='' WHERE id=? AND state IN ('draft','approved')",(ident,)).rowcount==1
    def purge(self):
        with self.store.connect() as db:
            return db.execute("DELETE FROM handoffs WHERE expires<=? OR state IN ('consumed','revoked')",(int(time.time()),)).rowcount

def consume_approved(ident):
    path=share_db()
    if not path.is_file(): return {"status":"unavailable"}
    return Handoffs(Store(path)).consume(ident)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="action",required=True)
    a=s.add_parser("draft"); a.add_argument("file"); a.add_argument("--ttl",type=int,default=600)
    a=s.add_parser("approve"); a.add_argument("id"); a.add_argument("--hash",required=True); a.add_argument("--confirm-cloud-share",action="store_true")
    a=s.add_parser("revoke"); a.add_argument("id")
    s.add_parser("purge")
    a=p.parse_args(); h=Handoffs(Store(share_db()))
    if a.action=="draft":
        path=Path(a.file)
        if not path.is_file(): p.error("Select an ordinary text file")
        with path.open("rb") as f: raw=f.read(LIMIT*4+4)
        if len(raw)>LIMIT*4+3: p.error("File too large")
        result=h.draft(raw.decode("utf-8-sig"),a.ttl)
    elif a.action=="approve": result=h.approve(a.id,a.hash,confirmed=a.confirm_cloud_share)
    elif a.action=="revoke": result={"revoked":h.revoke(a.id)}
    else: result={"purged":h.purge()}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
