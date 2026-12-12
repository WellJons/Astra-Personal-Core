"""Local suggestions from existing task history; no monitoring or auto execution."""
import argparse
import json
from datetime import datetime,timedelta,timezone
from itertools import combinations
from .store import Store,SCOPES,validate_scope
from .skills import ALLOWED,specification
from .profile import config_dir

def pattern_id(steps):
    return "routine:"+"+".join(sorted(steps))

PATTERNS=frozenset(pattern_id(s) for n in range(1,len(ALLOWED)+1) for s in combinations(sorted(ALLOWED),n))
SNOOZES={"snooze_7d":7,"snooze_30d":30}
DECISIONS=tuple(SNOOZES)+("dismiss","restore")

def _stamp(now):
    if not isinstance(now,datetime) or now.tzinfo is None or now.utcoffset() is None:raise ValueError("Timezone-aware time required")
    return now.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def _covered(db,scope,steps):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='skill_proposals'").fetchone():return False
    for row in db.execute("SELECT spec FROM skill_proposals WHERE scope=? AND state IN ('approved','draft')",(scope,)):
        try:
            spec=json.loads(row["spec"])
            checked=specification(spec["name"],spec["steps"])
            if checked==spec and set(steps).issubset(checked["steps"]):return True
        except (ValueError,TypeError,KeyError):continue
    return False

def feedback(store,scope,suggestion_id,decision,now=None):
    validate_scope(scope)
    if not isinstance(suggestion_id,str) or suggestion_id not in PATTERNS or not isinstance(decision,str) or decision not in DECISIONS:
        raise ValueError("Invalid suggestion or decision")
    now=datetime.now(timezone.utc) if now is None else now
    _stamp(now)
    until=_stamp(now+timedelta(days=SNOOZES[decision])) if decision in SNOOZES else None
    with store.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS initiative_feedback(
            scope TEXT NOT NULL, pattern_id TEXT NOT NULL, decision TEXT NOT NULL, until_at TEXT,
            PRIMARY KEY(scope,pattern_id))""")
        if decision=="restore":
            db.execute("DELETE FROM initiative_feedback WHERE scope=? AND pattern_id=?",(scope,suggestion_id))
        else:
            db.execute("""INSERT INTO initiative_feedback(scope,pattern_id,decision,until_at) VALUES(?,?,?,?)
                ON CONFLICT(scope,pattern_id) DO UPDATE SET decision=excluded.decision,until_at=excluded.until_at""",
                (scope,suggestion_id,"snooze" if until else "dismiss",until))
    return {"status":"saved","saved":True,"scope":scope,"suggestion_id":suggestion_id,"decision":decision,
            "until_utc":until,"auto_execute":False,"auto_schedule":False}

def local_feedback(scope,suggestion_id,decision):
    path=config_dir()/"core.sqlite3"
    if not path.is_file():return {"status":"unavailable","saved":False}
    return feedback(Store(path),scope,suggestion_id,decision)

def suggestions(store,scope,days=14,minimum=3,*,now=None):
    validate_scope(scope)
    if type(days) is not int or not 1<=days<=90 or type(minimum) is not int or not 2<=minimum<=100:
        raise ValueError("Invalid observation window")
    now=datetime.now(timezone.utc) if now is None else now
    current=_stamp(now)
    with store.connect() as db:
        rows=db.execute("""SELECT tool,COUNT(*) AS n,COUNT(DISTINCT date(created_at)) AS active_days,MAX(created_at) AS latest_success_at
           FROM tasks WHERE scope=? AND state='succeeded' AND created_at BETWEEN ? AND ?
           GROUP BY tool HAVING COUNT(*)>=? AND COUNT(DISTINCT date(created_at))>=2
           ORDER BY n DESC,active_days DESC,tool LIMIT 50""",(scope,_stamp(now-timedelta(days=days)),current,minimum))
        found=[dict(row) for row in rows if row["tool"] in ALLOWED]
        if not found:return []
        steps=[row["tool"] for row in found]
        ident=pattern_id(steps)
        if _covered(db,scope,steps):return []
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='initiative_feedback'").fetchone():
            if db.execute("""SELECT 1 FROM initiative_feedback WHERE scope=? AND pattern_id=?
                AND (decision='dismiss' OR (decision='snooze' AND until_at>?))""",(scope,ident,current)).fetchone():return []
    evidence="; ".join(f"{row['tool']}: {row['n']} successful runs across {row['active_days']} days (latest {row['latest_success_at']})" for row in found)
    return [{"scope":scope,"suggestion_id":ident,"reason":"Repeated successful local diagnostics on multiple days","window_days":days,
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
