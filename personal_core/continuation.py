"""Rank explicitly saved work; never start an automation or infer consent."""
import json
from datetime import datetime, timedelta, timezone
from .checkpoints import checkpoint_db, local_checkpoints, alias_check
from .research import MARKER, validate

SNOOZES={"snooze_1h":1,"snooze_24h":24,"snooze_7d":168}
DECISIONS=tuple(SNOOZES)+("dismiss","restore")
MAX_AGE_DAYS=90
ALLOWED_AGE_DAYS=(14,30,90,180)

def utc_now(): return datetime.now(timezone.utc)
def stamp(value):
    if not isinstance(value,datetime) or value.tzinfo is None: raise ValueError("Timezone-aware time required")
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def candidate(row):
    state=row["state"]
    kind="project"
    if row["alias"].startswith("research-"):
        try:
            progress=json.loads(row["summary"])
            if not isinstance(progress,dict) or progress.pop("kind",None)!=MARKER: return None
            progress=validate(progress)
        except (ValueError,TypeError): return None
        reason=progress["stop_reason"]
        if not ((state=="active" and reason=="in_progress") or (state=="blocked" and reason=="timeout")):
            return None
        kind="research"
        next_step=progress["pending"]
        summary=progress["findings"]
        extra={"goal":progress["goal"],"findings":progress["findings"],"sources":progress["sources"]}
    elif state=="active":
        next_step=row["next_step"]
        summary=row["summary"]
        extra={}
    else: return None
    if not isinstance(next_step,str) or not next_step.strip(): return None
    blockers=row["blockers"] if "blockers" in row.keys() else ""
    return {"alias":row["alias"],"title":row["title"],"revision":row["revision"],"kind":kind,
            "state":state,"summary":summary,"blockers":blockers,"next_step":next_step,
            "saved_at_utc":row["created_at"],"resume_tool":"personal_research_resume" if kind=="research" else "personal_project_resume",
            **extra}

class Continuation:
    def __init__(self,checkpoints): self.checkpoints=checkpoints
    def suggest(self,now=None,max_age_days=MAX_AGE_DAYS):
        if type(max_age_days) is not int or max_age_days not in ALLOWED_AGE_DAYS: raise ValueError('Invalid continuation horizon')
        now=utc_now() if now is None else now
        with self.checkpoints.store.connect() as db:
            rows=db.execute("""SELECT p.alias,p.title,p.revision,h.state,h.summary,h.next_step,h.blockers,h.created_at
                FROM checkpoint_projects p JOIN checkpoint_history h ON p.alias=h.alias AND p.revision=h.revision
                LEFT JOIN continuation_feedback f ON f.alias=p.alias AND f.revision=p.revision
                WHERE p.enabled=1 AND h.state IN ('active','blocked')
                  AND h.created_at BETWEEN ? AND ?
                  AND (f.alias IS NULL OR (f.decision='snooze' AND f.until_at<=?))
                ORDER BY h.created_at DESC,p.alias ASC LIMIT 50""",
                (stamp(now-timedelta(days=max_age_days)),stamp(now),stamp(now)))
            found=[]
            for row in rows:
                item=candidate(row)
                if item: found.append(item)
                if len(found)==3: break
        return {"status":"ok","candidates":found,"lookback_days":max_age_days,"reference_only":True,"auto_resume":False,
                "note":"Saved owner-enabled checkpoint context, not verified current state. On an explicit continue request, read the matching checkpoint and proceed; do not execute system commands or mutate project state. If several candidates are equally relevant, ask one concise clarification."}
    def feedback(self,alias,revision,decision,now=None):
        alias_check(alias)
        if type(revision) is not int or not 1<=revision<=2**63-1 or not isinstance(decision,str) or decision not in DECISIONS:
            raise ValueError("Invalid feedback")
        now=utc_now() if now is None else now
        stamp(now)
        with self.checkpoints.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("""SELECT p.alias,p.title,p.revision,h.state,h.summary,h.next_step,h.created_at
                FROM checkpoint_projects p JOIN checkpoint_history h ON p.alias=h.alias AND p.revision=h.revision
                WHERE p.enabled=1 AND p.alias=?""",(alias,)).fetchone()
            if row is None:return {"status":"unavailable","saved":False}
            if row["revision"]!=revision:return {"status":"revision_conflict","saved":False}
            if candidate(row) is None:return {"status":"not_eligible","saved":False}
            if decision=="restore":
                db.execute("DELETE FROM continuation_feedback WHERE alias=? AND revision=?",(alias,revision))
                until=None
            else:
                until=stamp(now+timedelta(hours=SNOOZES[decision])) if decision in SNOOZES else None
                db.execute("""INSERT INTO continuation_feedback(alias,revision,decision,until_at) VALUES(?,?,?,?)
                    ON CONFLICT(alias) DO UPDATE SET revision=excluded.revision,decision=excluded.decision,until_at=excluded.until_at""",
                    (alias,revision,"snooze" if until else "dismiss",until))
        return {"status":"saved","saved":True,"alias":alias,"revision":revision,"decision":decision,"until_utc":until,"auto_resume":False}

def suggest_continuation(max_age_days=MAX_AGE_DAYS):
    if not checkpoint_db().is_file(): return {"status":"ok","candidates":[],"lookback_days":max_age_days,"auto_resume":False}
    return Continuation(local_checkpoints()).suggest(max_age_days=max_age_days)

def record_feedback(alias,revision,decision):
    if not checkpoint_db().is_file():return {"status":"unavailable","saved":False}
    return Continuation(local_checkpoints()).feedback(alias,revision,decision)
