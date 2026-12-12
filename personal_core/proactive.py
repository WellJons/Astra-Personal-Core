"""Read-only local overview for natural continuation and useful initiative."""
from datetime import datetime,timedelta,timezone
from .continuation import suggest_continuation, ALLOWED_AGE_DAYS
from .initiative import local_suggestions
from .profile import config_dir
from .reminders import ReminderStore
from .store import SCOPES
from .activity import read_activity
import sqlite3


def _attention(item,now):
    state=item.get("state")
    if state=="uncertain":return 0,"needs_review"
    if state=="missed":return 1,"missed"
    if state=="dispatching":return 2,"in_flight"
    try:due=datetime.fromisoformat(item["due_at_utc"].replace("Z","+00:00")).astimezone(timezone.utc)
    except (KeyError,TypeError,ValueError):return 5,"unknown"
    if due<=now:return 3,"overdue"
    if due<=now+timedelta(hours=24):return 4,"upcoming"
    return 5,"scheduled"


PURPOSES=("overview","continue","attention")


def local_proactive_brief(max_age_days=90,purpose="overview"):
    """Aggregate saved state only; no provider, command, reminder trigger or checkpoint mutation."""
    if type(max_age_days) is not int or max_age_days not in ALLOWED_AGE_DAYS:
        raise ValueError('Invalid continuation horizon')
    if purpose not in PURPOSES:raise ValueError('Invalid brief purpose')
    now=datetime.now(timezone.utc)
    activity=read_activity(now=now)
    mode=activity.get("mode") if activity.get("status")=="active" else None
    try:
        project_result=suggest_continuation(max_age_days)
        projects=project_result.get("candidates",[]) if isinstance(project_result,dict) else []
        project_status=project_result.get("status","ok") if isinstance(project_result,dict) else "unavailable"
    except (ValueError,OSError,RuntimeError,sqlite3.Error):
        projects=[];project_status="unavailable"
    db_path=config_dir()/"core.sqlite3"
    reminders=[]
    routines=[]
    reminder_store_status="not_requested" if purpose=="continue" else "not_initialized"
    if purpose!="continue" and db_path.is_file():
        try:
            store=ReminderStore(db_path)
            reminder_store_status="ok"
            for scope in SCOPES:
                page=store.list(scope,limit=8,attention_first=True)
                for item in page.get("reminders",[]):
                    rank,attention=_attention(item,now)
                    reminders.append({**item,"attention":attention,"_rank":rank})
            reminders.sort(key=lambda item:(item["_rank"],item.get("scope")!=mode,item.get("due_at_utc",""),item.get("scope",""),item.get("id","")))
            routine_scopes=("work","development") if mode is None else ((mode,) if mode in ("work","development") else ())
            for scope in routine_scopes:
                try:routines.extend(local_suggestions(scope,14,3))
                except (ValueError,OSError,RuntimeError,sqlite3.Error):continue
        except (OSError,RuntimeError,ValueError,sqlite3.Error):
            reminder_store_status="unavailable"
    for item in reminders:item.pop("_rank",None)
    recommended=None
    if purpose=="continue":
        if len(projects)==1:
            recommended={"kind":"project","alias":projects[0]["alias"],"resume_tool":projects[0].get("resume_tool","personal_project_resume")}
    elif purpose=="attention":
        urgent=next((r for r in reminders if r["attention"] in ("needs_review","missed","overdue")),None)
        upcoming=next((r for r in reminders if r["attention"]=="upcoming"),None)
        chosen=urgent or upcoming
        if chosen is not None:
            recommended={"kind":"reminder","id":chosen["id"],"scope":chosen["scope"],"attention":chosen["attention"]}
        elif mode not in ("rest","gaming","personal") and routines:
            selected=routines[0]
            recommended={"kind":"routine","suggestion_id":selected.get("suggestion_id"),"scope":selected.get("scope")}
    return {
        "status":"ok",
        "purpose":purpose,"recommended":recommended,
        "projects":projects[:3],
        "project_store_status":project_status,
        "activity":activity,
        "lookback_days":max_age_days,
        "reminders":reminders[:8],
        "routine_suggestions":routines[:2],
        "reminder_store_status":reminder_store_status,
        "now_utc":now.isoformat(timespec="seconds").replace("+00:00","Z"),
        "network_called":False,
        "auto_resume":False,
        "auto_execute":False,
        "auto_schedule":False,
        "source":"local_saved_state",
        "note":"Historical local context only. Respect the explicitly selected activity mode and avoid unrelated routine proposals. Urgent reminders remain visible regardless of mode. Projects have no scope classification: never guess their scope. Select one relevant next step; do not dump unrelated reminders or treat a saved checkpoint as verified current state."
    }
