"""Local one-time and fixed-offset recurring reminders; delivery is routed only through owner-configured native triggers."""
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .profile import config_dir
from .store import validate_scope

_ID = re.compile(r"[0-9a-f]{32}\Z")
MAX_DAYS = 365
MIN_LEAD_SECONDS = 30
STALE_AFTER = timedelta(hours=24)
REPEAT_DAYS = {"daily": 1, "weekly": 7}


def _utc(value=None):
    value = datetime.now(timezone.utc) if value is None else value
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timezone-aware datetime required")
    return value.astimezone(timezone.utc)


def _stamp(value):
    return _utc(value).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_due(value, now=None):
    if not isinstance(value, str) or not value.strip() or len(value) > 64 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Invalid reminder time")
    try:
        due = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Use an ISO-8601 date/time with an explicit UTC offset") from exc
    if due.tzinfo is None or due.utcoffset() is None:
        raise ValueError("An explicit UTC offset is required")
    current = _utc(now)
    due = due.astimezone(timezone.utc)
    if due < current + timedelta(seconds=MIN_LEAD_SECONDS):
        raise ValueError("Reminder must be at least 30 seconds in the future")
    if due > current + timedelta(days=MAX_DAYS):
        raise ValueError("Reminder cannot be more than 365 days ahead")
    return due


class ReminderStore:
    def __init__(self, path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reminders(
                    id TEXT PRIMARY KEY,
                    scope TEXT NOT NULL,
                    title TEXT NOT NULL,
                    due_at_utc TEXT NOT NULL,
                    due_at_display TEXT NOT NULL,
                    state TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    dispatched_at TEXT
                );
                CREATE INDEX IF NOT EXISTS reminders_due
                    ON reminders(state, due_at_utc);
                CREATE INDEX IF NOT EXISTS reminders_scope
                    ON reminders(scope, state, due_at_utc);
            """)

            # Serialize additive migration so existing one-time reminders remain intact.
            db.execute("BEGIN IMMEDIATE")
            columns={row["name"] for row in db.execute("PRAGMA table_info(reminders)")}
            for name,definition in (("recurrence","TEXT NOT NULL DEFAULT 'none'"),
                                    ("last_outcome","TEXT"),
                                    ("last_due_at_utc","TEXT"),
                                    ("skipped_occurrences","INTEGER NOT NULL DEFAULT 0")):
                if name not in columns:
                    db.execute(f"ALTER TABLE reminders ADD COLUMN {name} {definition}")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, scope, title, due_at, *, now=None, recurrence="none"):
        validate_scope(scope)
        if not isinstance(recurrence,str) or recurrence not in ("none",*REPEAT_DAYS):
            raise ValueError("Invalid recurrence")
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 160 or any(ord(c) < 32 or ord(c) == 127 for c in title):
            raise ValueError("Reminder title must contain 1-160 printable characters")
        due = _parse_due(due_at, now)
        display = datetime.fromisoformat(due_at.strip().replace("Z", "+00:00")).isoformat(timespec="seconds")
        ident = uuid.uuid4().hex
        with self.connect() as db:
            db.execute(
                "INSERT INTO reminders(id,scope,title,due_at_utc,due_at_display,state,recurrence) VALUES(?,?,?,?,?,'pending',?)",
                (ident, scope, title.strip(), _stamp(due), display, recurrence),
            )
        return {"status": "saved", "id": ident, "scope": scope, "title": title.strip(),
                "due_at": display, "due_at_utc": _stamp(due), "state": "pending",
                "recurrence":recurrence,"fixed_offset":True}

    def list(self, scope, limit=20, *, attention_first=False):
        validate_scope(scope)
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError("Invalid reminder limit")
        order = ("CASE state WHEN 'uncertain' THEN 0 WHEN 'missed' THEN 1 WHEN 'dispatching' THEN 2 ELSE 3 END"
                 if attention_first else
                 "CASE state WHEN 'pending' THEN 0 WHEN 'dispatching' THEN 1 WHEN 'uncertain' THEN 2 ELSE 3 END")
        with self.connect() as db:
            rows = db.execute(
                f"""SELECT id,scope,title,due_at_display,due_at_utc,state,created_at,
                          recurrence,last_outcome,last_due_at_utc,skipped_occurrences
                   FROM reminders WHERE scope=? AND state IN ('pending','dispatching','missed','uncertain')
                   ORDER BY {order}, due_at_utc ASC, id ASC LIMIT ?""",
                (scope, limit),
            )
            return {"status": "ok", "reminders": [
                {"id": r["id"], "scope": r["scope"], "title": r["title"],
                 "due_at": r["due_at_display"], "due_at_utc": r["due_at_utc"],
                 "state": r["state"], "created_at": r["created_at"],
                 "recurrence":r["recurrence"],"last_outcome":r["last_outcome"],
                 "last_due_at_utc":r["last_due_at_utc"],"skipped_occurrences":r["skipped_occurrences"]} for r in rows
            ]}

    def cancel(self, scope, ident):
        validate_scope(scope)
        if not isinstance(ident, str) or not _ID.fullmatch(ident):
            raise ValueError("Invalid reminder ID")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT state,recurrence FROM reminders WHERE scope=? AND id=?",(scope,ident)).fetchone()
            in_flight=bool(row and row["state"]=="dispatching" and row["recurrence"]!="none")
            changed = db.execute(
                """UPDATE reminders SET state='cancelled' WHERE scope=? AND id=?
                   AND (state='pending' OR (state='dispatching' AND recurrence!='none'))""",
                (scope, ident),
            ).rowcount
        return {"status": "cancelled" if changed else "not_pending", "cancelled": changed == 1, "id": ident,
                "in_flight_may_deliver":in_flight}

    def _advance(self,db,row,outcome,now):
        """One atomic transition; skip old occurrences and preserve the original offset."""
        current=_utc(now)
        due=datetime.fromisoformat(row["due_at_display"])
        period=timedelta(days=REPEAT_DAYS[row["recurrence"]])
        # Advance strictly beyond now, including after clock changes or a long shutdown.
        steps=max(1,(current-due)//period+1)
        next_due=due+steps*period
        skipped=steps if outcome=="missed" else steps-1
        db.execute("""UPDATE reminders SET state='pending',due_at_utc=?,due_at_display=?,
            last_outcome=?,last_due_at_utc=?,dispatched_at=?,skipped_occurrences=skipped_occurrences+?
            WHERE id=?""",(_stamp(next_due),next_due.isoformat(timespec="seconds"),outcome,
            row["due_at_utc"],_stamp(current),skipped,row["id"]))

    def expire_stale(self, now=None):
        current=_utc(now)
        cutoff = _stamp(current - STALE_AFTER)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows=db.execute("SELECT * FROM reminders WHERE state='pending' AND recurrence!='none' AND due_at_utc<?",(cutoff,)).fetchall()
            for row in rows:self._advance(db,row,"missed",current)
            return len(rows)+db.execute(
                "UPDATE reminders SET state='missed' WHERE state='pending' AND recurrence='none' AND due_at_utc<?",
                (cutoff,),
            ).rowcount

    def recover_inflight(self, now=None):
        """A process restart makes an interrupted delivery uncertain; never replay it."""
        current=_utc(now)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows=db.execute("SELECT * FROM reminders WHERE state='dispatching' AND recurrence!='none'").fetchall()
            for row in rows:self._advance(db,row,"uncertain",current)
            return len(rows)+db.execute(
                "UPDATE reminders SET state='uncertain',dispatched_at=? WHERE state='dispatching' AND recurrence='none'",
                (_stamp(current),),
            ).rowcount

    def claim_due(self, now=None):
        current = _stamp(_utc(now))
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                """SELECT id,scope,title,due_at_display,due_at_utc,recurrence
                   FROM reminders WHERE state='pending' AND due_at_utc<=?
                   ORDER BY due_at_utc,id LIMIT 1""",
                (current,),
            ).fetchone()
            if row is None:
                return None
            if db.execute(
                "UPDATE reminders SET state='dispatching' WHERE id=? AND state='pending'",
                (row["id"],),
            ).rowcount != 1:
                return None
            return dict(row)

    def finish(self, ident, state, now=None, *, expected_due=None):
        if state not in ("fired", "uncertain"):
            raise ValueError("Invalid delivery state")
        current=_utc(now)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM reminders WHERE id=? AND state='dispatching'",(ident,)).fetchone()
            if row is None or (expected_due is not None and row["due_at_utc"]!=expected_due):return False
            if row["recurrence"]!="none":
                self._advance(db,row,state,current)
                return True
            return db.execute(
                "UPDATE reminders SET state=?,dispatched_at=? WHERE id=? AND state='dispatching'",
                (state, _stamp(current), ident),
            ).rowcount == 1

    def release(self, ident):
        """Release a claim only if the trigger call has not started."""
        with self.connect() as db:
            return db.execute(
                "UPDATE reminders SET state='pending' WHERE id=? AND state='dispatching'",
                (ident,),
            ).rowcount == 1

    def counts(self):
        with self.connect() as db:
            rows = db.execute("SELECT state,COUNT(*) AS n FROM reminders GROUP BY state")
            return {r["state"]: r["n"] for r in rows}


def local_reminders():
    return ReminderStore(config_dir() / "core.sqlite3")
