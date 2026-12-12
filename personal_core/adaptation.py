"""Explicit, durable response preferences; no transcript collection or inferred traits."""
import sqlite3
from contextlib import closing
from pathlib import Path
from .profile import OPTIONS, config_dir

KEYS = ("language", "detail", "commands", "initiative", "work_continuation")

def db_path():
    return config_dir() / "adaptation.sqlite3"

def read_overrides(path=None):
    path = Path(path) if path is not None else db_path()
    if not path.exists():
        return {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
        rows = db.execute("SELECT preference, value FROM overrides").fetchall()
    return {key: value for key, value in rows if key in KEYS and value in OPTIONS[key]}

def change_preference(key, value, *, confirmed=False, path=None):
    if confirmed is not True:
        raise PermissionError("Explicit user request required")
    if key not in KEYS and key != "all":
        raise ValueError("Unknown response preference")
    if not isinstance(value, str) or (value != "reset" and (key == "all" or value not in OPTIONS[key])):
        raise ValueError("Invalid response preference")
    path = Path(path) if path is not None else db_path()
    if value == "reset" and not path.exists():
        return {"status": "ok", "changed": False, "overrides": {}}
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS overrides(preference TEXT PRIMARY KEY, value TEXT NOT NULL)")
        if key == "all":
            changed = db.execute("DELETE FROM overrides").rowcount
        elif value == "reset":
            changed = db.execute("DELETE FROM overrides WHERE preference=?", (key,)).rowcount
        else:
            changed = db.execute("""INSERT INTO overrides(preference,value) VALUES(?,?)
                ON CONFLICT(preference) DO UPDATE SET value=excluded.value
                WHERE overrides.value<>excluded.value""", (key, value)).rowcount
    return {"status": "ok", "changed": bool(changed), "overrides": read_overrides(path),
            "stored_raw_text": False, "persona": "preserve_native"}

def effective_preferences(base, path=None):
    base = {k: v for k, v in base.items() if k in KEYS and v in OPTIONS[k]}
    try:
        overrides = read_overrides(path)
    except (OSError, sqlite3.Error):
        return base, {}, "unavailable"
    return base | overrides, overrides, "ok"
