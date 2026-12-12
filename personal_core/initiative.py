"""Local suggestions from existing task history; no monitoring or auto execution."""
import argparse
import json
from .store import Store,SCOPES,validate_scope
from .skills import ALLOWED,specification
from .profile import config_dir

def suggestions(store,scope,days=14,minimum=3):
    validate_scope(scope)
    if type(days) is not int or not 1<=days<=90 or type(minimum) is not int or not 2<=minimum<=100:
        raise ValueError("Invalid observation window")
    with store.connect() as db:
        rows=db.execute("""SELECT tool,COUNT(*) AS n,COUNT(DISTINCT date(created_at)) AS active_days,MAX(created_at) AS latest_success_at
           FROM tasks WHERE scope=? AND state='succeeded' AND created_at>=datetime('now',?)
           GROUP BY tool HAVING COUNT(*)>=? AND COUNT(DISTINCT date(created_at))>=2
           ORDER BY n DESC,active_days DESC,tool LIMIT 50""",(scope,f"-{days} days",minimum))
        found=[dict(row) for row in rows if row["tool"] in ALLOWED]
    if not found:return []
    evidence="; ".join(f"{row['tool']}: {row['n']} successful runs across {row['active_days']} days (latest {row['latest_success_at']})" for row in found)
    return [{"scope":scope,"reason":"Repeated successful local diagnostics on multiple days","window_days":days,
             "minimum_successes":minimum,"observations":found,"evidence_summary":evidence,
             "proposal":specification("routine-health",[row["tool"] for row in found]),
             "review_required":True,"auto_execute":False,"auto_schedule":False}]

def local_suggestions(scope,days=14,minimum=3):
    validate_scope(scope)
    path=config_dir()/"core.sqlite3"
    if not path.is_file():return []
    return suggestions(Store(path),scope,days,minimum)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True);p.add_argument("scope",choices=SCOPES)
    p.add_argument("--days",type=int,default=14);p.add_argument("--minimum",type=int,default=3);a=p.parse_args()
    print(json.dumps(suggestions(Store(a.db),a.scope,a.days,a.minimum),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
