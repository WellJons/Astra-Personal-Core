"""Durable, operator-approved local diagnostic plans. No remote or generated commands."""
import argparse
import hashlib
import json
import uuid
from .store import Store,SCOPES,validate_scope
from .tools import TOOLS

CATALOG_VERSION=1
CATALOG={"local-health":("system.info","system.disk")}
def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()
def describe(name):
    if name not in CATALOG: raise ValueError("Unknown plan")
    return {"name":name,"version":CATALOG_VERSION,"steps":list(CATALOG[name]),"read_only":True}

class Plans:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS plans(
                id TEXT PRIMARY KEY, scope TEXT NOT NULL, spec TEXT NOT NULL,
                hash TEXT NOT NULL, state TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS plan_steps(
                plan_id TEXT NOT NULL, ordinal INTEGER NOT NULL, tool TEXT NOT NULL,
                state TEXT NOT NULL, result TEXT, PRIMARY KEY(plan_id,ordinal));
            """)
    def create(self,scope,name):
        validate_scope(scope)
        spec={"scope":scope,**describe(name)}
        ident=uuid.uuid4().hex
        with self.store.connect() as db:
            db.execute("INSERT INTO plans(id,scope,spec,hash,state) VALUES(?,?,?,?,'draft')",(ident,scope,canonical(spec),digest(spec)))
            db.executemany("INSERT INTO plan_steps(plan_id,ordinal,tool,state) VALUES(?,?,?,'pending')",[(ident,i,t) for i,t in enumerate(spec["steps"])])
        return self.inspect(scope,ident)
    def inspect(self,scope,ident):
        validate_scope(scope)
        with self.store.connect() as db:
            row=db.execute("SELECT * FROM plans WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None: raise KeyError("Unknown plan")
            result=dict(row)
            result["spec"]=json.loads(result["spec"])
            result["steps"]=[]
            for item in db.execute("SELECT ordinal,tool,state,result FROM plan_steps WHERE plan_id=? ORDER BY ordinal",(ident,)):
                d=dict(item); d["result"]=json.loads(d["result"]) if d["result"] else None
                result["steps"].append(d)
            return result
    def execute(self,scope,ident,approved_hash):
        record=self.inspect(scope,ident)
        expected={"scope":scope,**describe(record["spec"]["name"])}
        if record["spec"]!=expected or digest(expected)!=record["hash"] or record["hash"]!=approved_hash:
            raise PermissionError("Approval does not match current plan")
        if [s["tool"] for s in record["steps"]]!=expected["steps"] or any(s["state"]!="pending" for s in record["steps"]):
            raise RuntimeError("Plan steps changed or already attempted")
        with self.store.connect() as db:
            if db.execute("UPDATE plans SET state='running' WHERE id=? AND scope=? AND state='draft' AND hash=?",(ident,scope,approved_hash)).rowcount!=1:
                raise RuntimeError("Plan already attempted or unavailable")
        failed=False
        for i,name in enumerate(expected["steps"]):
            with self.store.connect() as db:
                if db.execute("UPDATE plan_steps SET state='running' WHERE plan_id=? AND ordinal=? AND tool=? AND state='pending' AND EXISTS(SELECT 1 FROM plans WHERE id=? AND state='running')",(ident,i,name,ident)).rowcount!=1:
                    raise RuntimeError("Step state changed")
            try:
                result=TOOLS[name]()
                payload=canonical(result)
                state="succeeded"
            except Exception as exc:
                payload=canonical({"error_type":type(exc).__name__})
                state="failed"; failed=True
            with self.store.connect() as db:
                if db.execute("UPDATE plan_steps SET state=?,result=? WHERE plan_id=? AND ordinal=? AND state='running'",(state,payload,ident,i)).rowcount!=1:
                    raise RuntimeError("Step outcome not recorded")
        with self.store.connect() as db:
            if db.execute("UPDATE plans SET state=? WHERE id=? AND scope=? AND state='running'",("partial_failure" if failed else "succeeded",ident,scope)).rowcount!=1:
                raise RuntimeError("Plan outcome not recorded")
        return self.inspect(scope,ident)
    def mark_interrupted(self,scope,ident,*,worker_stopped=False):
        validate_scope(scope)
        if not worker_stopped: raise PermissionError("Confirm worker is stopped")
        with self.store.connect() as db:
            if db.execute("UPDATE plans SET state='uncertain' WHERE scope=? AND id=? AND state='running'",(scope,ident)).rowcount!=1:
                raise RuntimeError("No running plan")
            db.execute("UPDATE plan_steps SET state='uncertain' WHERE plan_id=? AND state='running'",(ident,))
            db.execute("UPDATE plan_steps SET state='skipped' WHERE plan_id=? AND state='pending'",(ident,))
        return self.inspect(scope,ident)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    s=p.add_subparsers(dest="action",required=True)
    for action in ("create","inspect","execute","interrupted"):
        cmd=s.add_parser(action); cmd.add_argument("scope",choices=SCOPES)
        if action=="create": cmd.add_argument("name",choices=CATALOG)
        else: cmd.add_argument("id")
        if action=="execute": cmd.add_argument("--approve-hash",required=True)
        if action=="interrupted": cmd.add_argument("--worker-stopped",action="store_true")
    a=p.parse_args(); plans=Plans(Store(a.db))
    if a.action=="create": result=plans.create(a.scope,a.name)
    elif a.action=="inspect": result=plans.inspect(a.scope,a.id)
    elif a.action=="execute": result=plans.execute(a.scope,a.id,a.approve_hash)
    else: result=plans.mark_interrupted(a.scope,a.id,worker_stopped=a.worker_stopped)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
