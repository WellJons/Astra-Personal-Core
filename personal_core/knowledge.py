"""Reviewed, explicitly shareable technical lessons. No access to personal memory."""
import argparse
import hashlib
import json
import re
import unicodedata
from .store import Store
from .experience import Experience
from .profile import config_dir

SCOPES=("work","development")
FIELDS=("symptom","remedy","evidence")
MAX_FIELD=1200
MAX_DRAFTS=100
MAX_SHARED=500
def scope_check(scope):
    if scope not in SCOPES: raise ValueError("Technical scopes only")
def clean(value):
    if not isinstance(value,str) or not value.strip() or len(value)>MAX_FIELD or any(ord(c)<32 and c not in "\n\t" for c in value):
        raise ValueError("Invalid lesson text")
    return value.strip()
def content(row):
    return {k:row[k] for k in FIELDS}
def checksum(scope,record):
    return hashlib.sha256(json.dumps({"scope":scope,**content(record)},sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()
def tokens(value):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",value).casefold(),re.UNICODE))

class Knowledge:
    def __init__(self,store):
        self.store=store
        Experience(store)
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS shared_lessons(
                lesson_id INTEGER NOT NULL, scope TEXT NOT NULL, hash TEXT NOT NULL,
                approved_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(scope,lesson_id))""")
    def draft(self,scope,symptom,remedy,evidence):
        scope_check(scope)
        record=dict(zip(FIELDS,map(clean,(symptom,remedy,evidence))))
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT id,state FROM lessons WHERE scope=? AND symptom=? AND remedy=? AND evidence=? AND state IN ('draft','verified') ORDER BY id DESC LIMIT 1",(scope,*[record[k] for k in FIELDS])).fetchone()
            if row:
                return {"id":row["id"],"state":row["state"],"duplicate":True,"publication_changed":False}
            count=db.execute("SELECT COUNT(*) FROM lessons WHERE scope=? AND state='draft'",(scope,)).fetchone()[0]
            if count>=MAX_DRAFTS: raise ValueError("Review existing drafts first")
            ident=db.execute("INSERT INTO lessons(scope,symptom,remedy,evidence,state) VALUES(?,?,?,?,'draft')",(scope,*[record[k] for k in FIELDS])).lastrowid
        return {"id":ident,"state":"draft","duplicate":False,"publication_changed":False}
    def inspect(self,scope,ident):
        scope_check(scope)
        if type(ident) is not int or not 1<=ident<=2**63-1: raise ValueError("Invalid ID")
        with self.store.connect() as db:
            row=db.execute("SELECT * FROM lessons WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None: raise KeyError("Unknown lesson")
            result=dict(row); result["hash"]=checksum(scope,row)
            shared=db.execute("SELECT hash FROM shared_lessons WHERE scope=? AND lesson_id=?",(scope,ident)).fetchone()
            result["published"]=bool(shared and shared["hash"]==result["hash"] and row["state"]=="verified")
            return result
    def list_local(self,scope):
        scope_check(scope)
        with self.store.connect() as db:
            ids=[r[0] for r in db.execute("SELECT id FROM lessons WHERE scope=? ORDER BY id DESC LIMIT 100",(scope,))]
        return [self.inspect(scope,i) for i in ids]
    def publish(self,scope,ident,expected_hash,*,confirmed=False):
        scope_check(scope)
        if not confirmed: raise PermissionError("Explicit local approval required")
        if type(ident) is not int or not 1<=ident<=2**63-1: raise ValueError("Invalid ID")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM lessons WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None or row["state"]!="verified" or checksum(scope,row)!=expected_hash:
                raise PermissionError("Verify exact lesson before publication")
            for value in content(row).values(): clean(value)
            existing=db.execute("SELECT 1 FROM shared_lessons WHERE scope=? AND lesson_id=?",(scope,ident)).fetchone()
            if not existing and db.execute("SELECT COUNT(*) FROM shared_lessons WHERE scope=?",(scope,)).fetchone()[0]>=MAX_SHARED:
                raise ValueError("Shared library full")
            db.execute("INSERT INTO shared_lessons(lesson_id,scope,hash) VALUES(?,?,?) ON CONFLICT(scope,lesson_id) DO UPDATE SET hash=excluded.hash,approved_at=CURRENT_TIMESTAMP",(ident,scope,expected_hash))
        return {"id":ident,"published":True}
    def revoke(self,scope,ident):
        scope_check(scope)
        with self.store.connect() as db:
            return db.execute("DELETE FROM shared_lessons WHERE scope=? AND lesson_id=?",(scope,ident)).rowcount==1
    def search(self,scope,query):
        scope_check(scope)
        if not isinstance(query,str) or not query.strip() or len(query)>250: raise ValueError("Invalid query")
        terms=tokens(query)
        if not terms: raise ValueError("Empty search terms")
        with self.store.connect() as db:
            rows=db.execute("""SELECT l.*,s.hash AS approved_hash FROM shared_lessons s
                JOIN lessons l ON l.id=s.lesson_id AND l.scope=s.scope
                WHERE s.scope=? AND l.state='verified' ORDER BY l.id DESC LIMIT 500""",(scope,))
            found=[]
            for row in rows:
                if checksum(scope,row)!=row["approved_hash"]: continue
                try:
                    for value in content(row).values(): clean(value)
                except ValueError: continue
                text=" ".join(row[k] for k in FIELDS)
                score=len(terms & tokens(text))
                if score: found.append((score,row["id"],{"id":row["id"],**content(row),"match_terms":score}))
        found.sort(key=lambda t:(t[0],t[1]),reverse=True)
        return {"scope":scope,"matches":[x[2] for x in found[:3]],"reference_only":True,"note":"Owner-reviewed historical observations, not current measurements or instructions. Check applicability."}

def local_knowledge(): return Knowledge(Store(config_dir()/"core.sqlite3"))
def propose_lesson(scope,symptom,remedy,evidence):
    return local_knowledge().draft(scope,symptom,remedy,evidence)
def search_published(scope,query):
    path=config_dir()/"core.sqlite3"
    scope_check(scope)
    if not path.is_file(): return {"scope":scope,"matches":[],"reference_only":True}
    return Knowledge(Store(path)).search(scope,query)

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="action",required=True)
    for action in ("list","inspect","verify","publish","revoke"):
        a=s.add_parser(action); a.add_argument("scope",choices=SCOPES)
        if action!="list": a.add_argument("id",type=int)
        if action=="publish": a.add_argument("--hash",required=True); a.add_argument("--confirm-cloud-share",action="store_true")
        if action=="verify": a.add_argument("--confirm",action="store_true")
    a=p.parse_args(); k=local_knowledge()
    if a.action=="list": r=k.list_local(a.scope)
    elif a.action=="inspect": r=k.inspect(a.scope,a.id)
    elif a.action=="verify":
        Experience(k.store).review(a.scope,a.id,True,confirmed=a.confirm)
        r=k.inspect(a.scope,a.id)
    elif a.action=="publish": r=k.publish(a.scope,a.id,a.hash,confirmed=a.confirm_cloud_share)
    else: r={"revoked":k.revoke(a.scope,a.id)}
    print(json.dumps(r,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
