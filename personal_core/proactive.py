"""Read-only local overview for natural continuation and useful initiative."""
from datetime import datetime,timedelta,timezone
from .continuation import suggest_continuation, ALLOWED_AGE_DAYS
from .initiative import local_suggestions
from .profile import config_dir
from .reminders import ReminderStore
from .store import SCOPES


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


def local_proactive_brief(max_age_days=90):
    """Aggregate saved state only; no provider, command, reminder trigger or checkpoint mutation."""
    if type(max_age_days) is not int or max_age_days not in ALLOWED_AGE_DAYS:
        raise ValueError('Invalid continuation horizon')
    now=datetime.now(timezone.utc)
    project_result=suggest_continuation(max_age_days)
    projects=project_result.get("candidates",[]) if isinstance(project_result,dict) else []
    db_path=config_dir()/"core.sqlite3"
    reminders=[]
    routines=[]
    reminder_store_status="not_initialized"
    if db_path.is_file():
        try:
            store=ReminderStore(db_path)
            reminder_store_status="ok"
            for scope in SCOPES:
                page=store.list(scope,limit=5)
                for item in page.get("reminders",[]):
                    rank,attention=_attention(item,now)
                    reminders.append({**item,"attention":attention,"_rank":rank})
            reminders.sort(key=lambda item:(item["_rank"],item.get("due_at_utc",""),item.get("scope","")))
            for scope in ("work","development"):
                try:routines.extend(local_suggestions(scope,14,3))
                except (ValueError,OSError,RuntimeError):continue
        except (OSError,RuntimeError,ValueError):
            reminder_store_status="unavailable"
    for item in reminders:item.pop("_rank",None)
    return {
        "status":"ok",
        "projects":projects[:3],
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
        "note":"Historical local context only. Select one relevant next step; do not dump unrelated reminders or treat a saved checkpoint as verified current state."
    }
