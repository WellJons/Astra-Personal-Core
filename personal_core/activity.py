"""Explicit temporary activity context; no foreground tracking, transcript or history."""
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .profile import config_dir
from .store import SCOPES

MODES=(*SCOPES,"rest")
MAX_MINUTES=720

def activity_path():
    return config_dir()/"activity.sqlite3"

def _now(now):
    now=datetime.now(timezone.utc) if now is None else now
    if not isinstance(now,datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Timezone-aware time required")
    return now.astimezone(timezone.utc)

def _packet(row,now):
    base={"source":"explicit_user_mode","tracks_apps":False,"captures_input":False,
          "changes_notifications":False,"auto_execute":False}
    if row is None:return {"status":"inactive","mode":None,**base}
    mode,started,expires=row
    if mode not in MODES:raise ValueError("Invalid stored mode")
    start=datetime.fromisoformat(started)
    end=datetime.fromisoformat(expires)
    if start.tzinfo is None or end.tzinfo is None or not start<end<=start+timedelta(minutes=MAX_MINUTES):
        raise ValueError("Invalid activity interval")
    if not start<=now<end:return {"status":"inactive","mode":None,**base}
    return {"status":"active","mode":mode,"expires_at_utc":end.isoformat(),
            "remaining_minutes":max(1,int((end-now).total_seconds()+59)//60),**base}

def read_activity(path=None,*,now=None):
    now=_now(now); path=Path(path) if path is not None else activity_path()
    if not path.is_file():return _packet(None,now)
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=5)) as db:
            row=db.execute("SELECT mode,started_at,expires_at FROM activity WHERE id=1").fetchone()
        return _packet(row,now)
    except (OSError,ValueError,TypeError,sqlite3.Error):
        return {"status":"unavailable","mode":None,"source":"explicit_user_mode","auto_execute":False}

def change_activity(action,mode="",minutes=60,*,confirmed=False,path=None,now=None):
    now=_now(now);path=Path(path) if path is not None else activity_path()
    if action=="status":return read_activity(path,now=now)
    if action not in ("start","clear"):raise ValueError("Invalid activity action")
    if confirmed is not True:raise PermissionError("Explicit user request required")
    if action=="start" and (mode not in MODES or type(minutes) is not int or not 1<=minutes<=MAX_MINUTES):
        raise ValueError("Invalid activity mode or duration")
    if action=="clear" and not path.exists():return {**_packet(None,now),"changed":False}
    path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path,timeout=5)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY CHECK(id=1),mode TEXT NOT NULL,started_at TEXT NOT NULL,expires_at TEXT NOT NULL)")
        if action=="clear":
            changed=bool(db.execute("DELETE FROM activity WHERE id=1").rowcount)
        else:
            db.execute("INSERT INTO activity VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET mode=excluded.mode,started_at=excluded.started_at,expires_at=excluded.expires_at",
                       (mode,now.isoformat(),(now+timedelta(minutes=minutes)).isoformat()))
            changed=True
        row=db.execute("SELECT mode,started_at,expires_at FROM activity WHERE id=1").fetchone()
    return {**_packet(row,now),"changed":changed}
