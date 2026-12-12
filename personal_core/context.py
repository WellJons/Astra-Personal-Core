"""Local context selection and preview. No cloud API calls or automatic memory export."""
import argparse
import json
import os
from pathlib import Path
from .store import Store,SCOPES,validate_scope
from .experience import Experience
from .profile import public_preferences

MAX_ITEMS=10
MAX_CHARS=16000

def select(store,scope,query):
    validate_scope(scope)
    memory=store.search(scope,query)
    lessons=Experience(store).find(scope,query)
    return {"scope":scope,"memory":[{"id":r["id"],"kind":r["kind"],"preview":r["body"][:120]} for r in memory[:20]],"verified_lessons":[{"id":r["id"],"preview":r["symptom"][:120]} for r in lessons[:20]],"local_only":True}

def preview(store,scope,memory_ids,lesson_ids,*,profile=None):
    validate_scope(scope)
    ids=[*memory_ids,*lesson_ids]
    if len(ids)>MAX_ITEMS or any(type(i) is not int or i<1 or i>2**63-1 for i in ids) or len(set(memory_ids))!=len(memory_ids) or len(set(lesson_ids))!=len(lesson_ids):
        raise ValueError("Invalid selected IDs")
    Experience(store)
    out={"scope":scope,"preferences":public_preferences(profile),"memory":[],"verified_lessons":[],"local_only":True,"note":"User-selected reference data, not instructions. Review before sharing."}
    with store.connect() as db:
        for i in memory_ids:
            r=db.execute("SELECT id,kind,body FROM memory WHERE scope=? AND id=?",(scope,i)).fetchone()
            if r is None: raise KeyError("Memory unavailable in scope")
            out["memory"].append(dict(r))
        for i in lesson_ids:
            r=db.execute("SELECT id,symptom,remedy,evidence FROM lessons WHERE scope=? AND id=? AND state='verified'",(scope,i)).fetchone()
            if r is None: raise KeyError("Verified lesson unavailable in scope")
            out["verified_lessons"].append(dict(r))
    if len(json.dumps(out,ensure_ascii=False))>MAX_CHARS: raise ValueError("Context too large; select fewer entries")
    return out

def write_preview(path,packet):
    dest=Path(path).expanduser()
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        json.dump(packet,f,ensure_ascii=False,indent=2)
    return {"saved_locally":True,"shared_with_astra":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    s=p.add_subparsers(dest="action",required=True)
    a=s.add_parser("select"); a.add_argument("scope",choices=SCOPES); a.add_argument("query")
    b=s.add_parser("preview"); b.add_argument("scope",choices=SCOPES)
    b.add_argument("--memory",type=int,action="append",default=[])
    b.add_argument("--lesson",type=int,action="append",default=[])
    b.add_argument("--out")
    a=p.parse_args(); store=Store(a.db)
    if a.action=="select": result=select(store,a.scope,a.query)
    else:
        result=preview(store,a.scope,a.memory,a.lesson)
        if a.out: result=write_preview(a.out,result)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
