import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path

SCOPES = ("personal", "work", "development", "gaming")
TRANSITIONS = {"queued": {"running", "cancelled"}, "running": {"succeeded", "failed", "uncertain"}, "uncertain": {"succeeded", "failed", "cancelled"}}

def validate_scope(scope):
    if scope not in SCOPES:
        raise ValueError("Unknown scope")

class Store:
    def __init__(self, path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, scope TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, scope TEXT NOT NULL, tool TEXT NOT NULL, state TEXT NOT NULL, result TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, task_id TEXT NOT NULL, state TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE INDEX IF NOT EXISTS memory_scope ON memory(scope,id);
            """)
    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    def remember(self, scope, kind, body):
        validate_scope(scope)
        if not isinstance(kind,str) or not kind.strip() or len(kind)>80 or not isinstance(body,str) or not body.strip() or len(body)>20000:
            raise ValueError("Invalid memory")
        with self.connect() as db:
            return db.execute("INSERT INTO memory(scope,kind,body) VALUES(?,?,?)",(scope,kind,body)).lastrowid
    def search(self, scope, query):
        validate_scope(scope)
        if not isinstance(query,str) or len(query)>2000:
            raise ValueError("Invalid query")
        with self.connect() as db:
            rows=db.execute("SELECT * FROM memory WHERE scope=? ORDER BY id DESC",(scope,))
            result=[]
            for row in rows:
                if query.casefold() in row["body"].casefold():
                    result.append(dict(row))
                    if len(result)==50: break
            return result
    def forget(self, scope, ident):
        validate_scope(scope)
        with self.connect() as db:
            return db.execute("DELETE FROM memory WHERE scope=? AND id=?",(scope,ident)).rowcount==1
    def enqueue(self, scope, tool):
        validate_scope(scope)
        ident=uuid.uuid4().hex
        with self.connect() as db:
            db.execute("INSERT INTO tasks(id,scope,tool,state) VALUES(?,?,?,'queued')",(ident,scope,tool))
            db.execute("INSERT INTO audit(task_id,state) VALUES(?,'queued')",(ident,))
        return ident
    def transition(self, scope, ident, expected, target, result=None):
        validate_scope(scope)
        if target not in TRANSITIONS.get(expected,set()):
            raise ValueError("Illegal transition")
        payload=None if result is None else json.dumps(result,ensure_ascii=False)
        with self.connect() as db:
            changed=db.execute("UPDATE tasks SET state=?,result=? WHERE scope=? AND id=? AND state=?",(target,payload,scope,ident,expected)).rowcount
            if changed!=1:
                raise RuntimeError("Task missing or state changed")
            db.execute("INSERT INTO audit(task_id,state) VALUES(?,?)",(ident,target))
    def task(self, scope, ident):
        validate_scope(scope)
        with self.connect() as db:
            row=db.execute("SELECT * FROM tasks WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None: raise KeyError("Unknown task")
            data=dict(row)
            data["result"]=json.loads(data["result"]) if data["result"] else None
            return data
