"""Local operator-reviewed troubleshooting notes; never sent to Astra automatically."""
import argparse
import json
from .store import Store,validate_scope

class Experience:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS lessons(
                id INTEGER PRIMARY KEY, scope TEXT NOT NULL, symptom TEXT NOT NULL,
                remedy TEXT NOT NULL, evidence TEXT NOT NULL, state TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    def record(self,scope,symptom,remedy,evidence):
        validate_scope(scope)
        if any(not isinstance(x,str) or not x.strip() or len(x)>4000 for x in (symptom,remedy,evidence)):
            raise ValueError("All fields required, up to 4000 characters")
        with self.store.connect() as db:
            return db.execute("INSERT INTO lessons(scope,symptom,remedy,evidence,state) VALUES(?,?,?,?,'draft')",(scope,symptom,remedy,evidence)).lastrowid
    def review(self,scope,ident,accepted,*,confirmed=False):
        validate_scope(scope)
        if not confirmed or type(accepted) is not bool: raise PermissionError("Operator review required")
        with self.store.connect() as db:
            n=db.execute("UPDATE lessons SET state=? WHERE scope=? AND id=? AND state='draft'",("verified" if accepted else "rejected",scope,ident)).rowcount
            if n!=1: raise ValueError("No matching draft")
    def find(self,scope,query,include_drafts=False):
        validate_scope(scope)
        if not isinstance(query,str) or len(query)>1000: raise ValueError("Invalid query")
        with self.store.connect() as db:
            rows=db.execute("SELECT * FROM lessons WHERE scope=? AND (state='verified' OR ?=1) ORDER BY id DESC",(scope,int(include_drafts)))
            result=[]
            for row in rows:
                if query.casefold() in (row["symptom"]+" "+row["remedy"]).casefold():
                    result.append(dict(row))
                    if len(result)==30: break
            return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    sub=p.add_subparsers(dest="action",required=True)
    r=sub.add_parser("record"); r.add_argument("scope"); r.add_argument("symptom"); r.add_argument("remedy"); r.add_argument("evidence")
    f=sub.add_parser("find"); f.add_argument("scope"); f.add_argument("query"); f.add_argument("--include-drafts",action="store_true")
    v=sub.add_parser("review"); v.add_argument("scope"); v.add_argument("id",type=int); v.add_argument("decision",choices=("accept","reject")); v.add_argument("--confirm",action="store_true")
    a=p.parse_args(); e=Experience(Store(a.db))
    if a.action=="record": result={"id":e.record(a.scope,a.symptom,a.remedy,a.evidence),"state":"draft"}
    elif a.action=="find": result=e.find(a.scope,a.query,a.include_drafts)
    else:
        e.review(a.scope,a.id,a.decision=="accept",confirmed=a.confirm)
        result={"state":"verified" if a.decision=="accept" else "rejected"}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
