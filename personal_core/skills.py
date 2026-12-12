"""Declarative skills assembled from existing read-only tools, not generated code."""
import argparse
import json
import re
import uuid
from .store import Store,SCOPES,validate_scope
from .plans import canonical,digest
from .tools import TOOLS

VERSION=1
ALLOWED=frozenset(("system.info","system.disk"))
NAME=re.compile(r"[a-z][a-z0-9-]{2,47}\Z")

def specification(name,steps):
    if not isinstance(name,str) or not NAME.fullmatch(name):
        raise ValueError("Invalid skill name")
    if not isinstance(steps,(list,tuple)) or not 1<=len(steps)<=4 or any(not isinstance(s,str) or s not in ALLOWED for s in steps) or len(set(steps))!=len(steps):
        raise ValueError("Only distinct approved diagnostic tool IDs are supported")
    return {"name":name,"steps":list(steps),"version":VERSION,"read_only":True}

class Skills:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS skill_proposals(
                id TEXT PRIMARY KEY, scope TEXT NOT NULL, spec TEXT NOT NULL,
                hash TEXT NOT NULL, state TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS skill_runs(
                id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL, scope TEXT NOT NULL,
                state TEXT NOT NULL, result TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS skill_steps(
                run_id TEXT NOT NULL, ordinal INTEGER NOT NULL, tool TEXT NOT NULL,
                state TEXT NOT NULL, result TEXT, PRIMARY KEY(run_id,ordinal));
            """)
    def propose(self,scope,name,steps):
        validate_scope(scope)
        spec=specification(name,steps)
        ident=uuid.uuid4().hex
        with self.store.connect() as db:
            db.execute("INSERT INTO skill_proposals(id,scope,spec,hash,state) VALUES(?,?,?,?,'draft')",(ident,scope,canonical(spec),digest({"scope":scope,**spec})))
        return self.inspect(scope,ident)
    def inspect(self,scope,ident):
        validate_scope(scope)
        with self.store.connect() as db:
            row=db.execute("SELECT * FROM skill_proposals WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None: raise KeyError("Unknown skill")
            d=dict(row); d["spec"]=json.loads(d["spec"])
            return d
    def list(self,scope):
        validate_scope(scope)
        with self.store.connect() as db:
            return [dict(r) for r in db.execute("SELECT id,state,hash,created_at FROM skill_proposals WHERE scope=? ORDER BY created_at DESC LIMIT 100",(scope,))]
    def checked(self,scope,ident,expected_hash):
        d=self.inspect(scope,ident)
        spec=specification(d["spec"]["name"],d["spec"]["steps"])
        if spec!=d["spec"] or d["hash"]!=expected_hash or digest({"scope":scope,**spec})!=expected_hash:
            raise PermissionError("Skill specification changed")
        return d
    def review(self,scope,ident,expected_hash,accept,*,confirmed=False):
        if not confirmed or type(accept) is not bool: raise PermissionError("Operator review required")
        self.checked(scope,ident,expected_hash)
        with self.store.connect() as db:
            if db.execute("UPDATE skill_proposals SET state=? WHERE id=? AND scope=? AND hash=? AND state='draft'",("approved" if accept else "rejected",ident,scope,expected_hash)).rowcount!=1:
                raise RuntimeError("Not a draft")
        return self.inspect(scope,ident)
    def revoke(self,scope,ident):
        validate_scope(scope)
        with self.store.connect() as db:
            if db.execute("UPDATE skill_proposals SET state='revoked' WHERE id=? AND scope=? AND state='approved'",(ident,scope)).rowcount!=1:
                raise RuntimeError("Not approved")
    def prepare_run(self,scope,ident,expected_hash):
        proposal=self.checked(scope,ident,expected_hash)
        if proposal["state"]!="approved": raise PermissionError("Skill not approved")
        rid=uuid.uuid4().hex
        with self.store.connect() as db:
            changed=db.execute("INSERT INTO skill_runs(id,proposal_id,scope,state) SELECT ?,id,scope,'prepared' FROM skill_proposals WHERE id=? AND scope=? AND state='approved' AND hash=?",(rid,ident,scope,expected_hash)).rowcount
            if changed!=1: raise PermissionError("Skill no longer approved")
            db.executemany("INSERT INTO skill_steps(run_id,ordinal,tool,state) VALUES(?,?,?,'pending')",[(rid,i,t) for i,t in enumerate(proposal["spec"]["steps"])])
        return self.run_status(scope,rid)
    def run_status(self,scope,rid):
        validate_scope(scope)
        with self.store.connect() as db:
            r=db.execute("SELECT * FROM skill_runs WHERE scope=? AND id=?",(scope,rid)).fetchone()
            if r is None: raise KeyError("Unknown run")
            d=dict(r)
            d["steps"]=[dict(s) for s in db.execute("SELECT ordinal,tool,state,result FROM skill_steps WHERE run_id=? ORDER BY ordinal",(rid,))]
            for s in d["steps"]:
                if s["result"] is not None: s["result"]=json.loads(s["result"])
            return d
    def execute(self,scope,rid,expected_hash,*,confirmed=False):
        if not confirmed: raise PermissionError("Confirm this run")
        run=self.run_status(scope,rid)
        proposal=self.checked(scope,run["proposal_id"],expected_hash)
        if run["state"]!="prepared" or proposal["state"]!="approved": raise PermissionError("Run unavailable")
        if [s["tool"] for s in run["steps"]]!=proposal["spec"]["steps"] or any(s["state"]!="pending" for s in run["steps"]):
            raise RuntimeError("Run differs from approved skill")
        with self.store.connect() as db:
            if db.execute("UPDATE skill_runs SET state='running' WHERE id=? AND scope=? AND state='prepared' AND EXISTS(SELECT 1 FROM skill_proposals WHERE id=? AND state='approved' AND hash=?)",(rid,scope,proposal["id"],expected_hash)).rowcount!=1: raise RuntimeError("Run already claimed or revoked")
        failed=False
        for i,name in enumerate(proposal["spec"]["steps"]):
            with self.store.connect() as db:
                if db.execute("UPDATE skill_steps SET state='running' WHERE run_id=? AND ordinal=? AND tool=? AND state='pending' AND EXISTS(SELECT 1 FROM skill_runs WHERE id=? AND state='running') AND EXISTS(SELECT 1 FROM skill_proposals WHERE id=? AND state='approved' AND hash=?)",(rid,i,name,rid,proposal["id"],expected_hash)).rowcount!=1:
                    db.execute("UPDATE skill_steps SET state='skipped' WHERE run_id=? AND state='pending'",(rid,))
                    db.execute("UPDATE skill_runs SET state='stopped' WHERE id=? AND state='running'",(rid,))
                    break
            try:
                output=TOOLS[name]()
                payload=canonical(output); state="succeeded"
            except Exception as exc:
                payload=canonical({"error_type":type(exc).__name__}); state="failed"; failed=True
            # Minimal local audit metadata feeds the initiative engine; raw output is not copied.
            task_id=self.store.enqueue(scope,name)
            self.store.transition(scope,task_id,"queued","running")
            self.store.transition(scope,task_id,"running",state,{"source":"approved_skill","skill_id":proposal["id"],"run_id":rid,"step":i})
            with self.store.connect() as db:
                if db.execute("UPDATE skill_steps SET state=?,result=? WHERE run_id=? AND ordinal=? AND state='running'",(state,payload,rid,i)).rowcount!=1: raise RuntimeError("Outcome not recorded")
        else:
            with self.store.connect() as db:
                if db.execute("UPDATE skill_runs SET state=? WHERE id=? AND state='running'",("partial_failure" if failed else "succeeded",rid)).rowcount!=1: raise RuntimeError("Outcome not recorded")
        return self.run_status(scope,rid)
    def interrupt(self,scope,rid,*,worker_stopped=False):
        validate_scope(scope)
        if not worker_stopped: raise PermissionError("Confirm worker stopped")
        with self.store.connect() as db:
            if db.execute("UPDATE skill_runs SET state='uncertain' WHERE scope=? AND id=? AND state='running'",(scope,rid)).rowcount!=1: raise RuntimeError("No running skill")
            db.execute("UPDATE skill_steps SET state='uncertain' WHERE run_id=? AND state='running'",(rid,))
            db.execute("UPDATE skill_steps SET state='skipped' WHERE run_id=? AND state='pending'",(rid,))
        return self.run_status(scope,rid)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--db",required=True)
    s=p.add_subparsers(dest="action",required=True)
    for action in ("propose","list","inspect","review","revoke","prepare","execute","status","interrupt"):
        a=s.add_parser(action); a.add_argument("scope",choices=SCOPES)
        if action=="propose": a.add_argument("name"); a.add_argument("steps",nargs="+")
        elif action!="list": a.add_argument("id")
        if action in ("review","prepare","execute"): a.add_argument("--hash",required=True)
        if action=="review": a.add_argument("decision",choices=("accept","reject"))
        if action in ("review","execute"): a.add_argument("--confirm",action="store_true")
        if action=="interrupt": a.add_argument("--worker-stopped",action="store_true")
    a=p.parse_args(); k=Skills(Store(a.db))
    if a.action=="propose": result=k.propose(a.scope,a.name,a.steps)
    elif a.action=="list": result=k.list(a.scope)
    elif a.action=="inspect": result=k.inspect(a.scope,a.id)
    elif a.action=="review": result=k.review(a.scope,a.id,a.hash,a.decision=="accept",confirmed=a.confirm)
    elif a.action=="revoke": k.revoke(a.scope,a.id); result={"state":"revoked"}
    elif a.action=="prepare": result=k.prepare_run(a.scope,a.id,a.hash)
    elif a.action=="execute": result=k.execute(a.scope,a.id,a.hash,confirmed=a.confirm)
    elif a.action=="status": result=k.run_status(a.scope,a.id)
    else: result=k.interrupt(a.scope,a.id,worker_stopped=a.worker_stopped)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
