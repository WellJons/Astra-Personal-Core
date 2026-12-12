"""Owner-enabled project checkpoints with bounded history and optimistic revisions.

Only explicit, non-sensitive summaries supplied to this module are stored.
No project files, credentials, personal memory or Git data are read.
"""
import argparse
import json
import re
import unicodedata
from .profile import config_dir
from .store import Store

ALIAS=re.compile(r"[a-z][a-z0-9-]{1,47}\Z")
STATES=("active","blocked","done","paused")
MAX_PROJECTS=50
HISTORY=20

def alias_check(alias):
    if not isinstance(alias,str) or not ALIAS.fullmatch(alias):
        raise ValueError("Invalid project alias")
def text_check(value,limit,required=True):
    if not isinstance(value,str) or len(value)>limit or (required and not value.strip()) or any(ord(c)<32 and c not in "\n\t" for c in value):
        raise ValueError("Invalid checkpoint text")
    return value.strip()

class Checkpoints:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS checkpoint_projects(
                alias TEXT PRIMARY KEY, title TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS checkpoint_history(
                alias TEXT NOT NULL, revision INTEGER NOT NULL, state TEXT NOT NULL,
                summary TEXT NOT NULL, next_step TEXT NOT NULL, blockers TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(alias,revision));
            CREATE TABLE IF NOT EXISTS checkpoint_autosave(
                alias TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS continuation_feedback(
                alias TEXT PRIMARY KEY, revision INTEGER NOT NULL,
                decision TEXT NOT NULL, until_at TEXT);
            CREATE TABLE IF NOT EXISTS diagnostic_cases(
                alias TEXT NOT NULL, case_id TEXT NOT NULL, topic TEXT NOT NULL,
                revision INTEGER NOT NULL, checkpoint_revision INTEGER NOT NULL,
                observations_json TEXT NOT NULL, updated_at TEXT NOT NULL,
                PRIMARY KEY(alias,case_id));
            CREATE TABLE IF NOT EXISTS research_refusals(
                alias TEXT NOT NULL, query_key TEXT NOT NULL, attempt INTEGER NOT NULL,
                state TEXT NOT NULL, revision INTEGER NOT NULL, original_created_at TEXT NOT NULL,
                retried_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(alias,query_key,attempt));
            CREATE TABLE IF NOT EXISTS research_queries(
                alias TEXT NOT NULL, query_key TEXT NOT NULL, request_id TEXT NOT NULL,
                query TEXT NOT NULL, state TEXT NOT NULL, results_json TEXT NOT NULL DEFAULT '[]',
                revision INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(alias,query_key));
            """)
    def register(self,alias,title,*,confirmed=False):
        if not confirmed: raise PermissionError("Owner consent required")
        alias_check(alias); title=text_check(title,100)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT COUNT(*) FROM checkpoint_projects").fetchone()[0]>=MAX_PROJECTS:
                raise ValueError("Project limit")
            db.execute("INSERT INTO checkpoint_projects(alias,title,enabled) VALUES(?,?,1)",(alias,title))
        return {"alias":alias,"enabled":True,"revision":0}
    def set_enabled(self,alias,enabled,*,confirmed=False):
        alias_check(alias)
        if type(enabled) is not bool or not confirmed: raise PermissionError("Owner consent required")
        with self.store.connect() as db:
            if db.execute("UPDATE checkpoint_projects SET enabled=? WHERE alias=?",(int(enabled),alias)).rowcount!=1:
                raise KeyError("Unknown project")
            if not enabled: db.execute("DELETE FROM checkpoint_autosave WHERE alias=?",(alias,))
        return {"alias":alias,"enabled":enabled}
    def set_autosave(self,alias,enabled,*,confirmed=False):
        alias_check(alias)
        if not confirmed or type(enabled) is not bool: raise PermissionError("Owner consent required")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT enabled FROM checkpoint_projects WHERE alias=?",(alias,)).fetchone()
            if row is None or (enabled and not row["enabled"]): raise ValueError("Project unavailable")
            if enabled: db.execute("INSERT OR IGNORE INTO checkpoint_autosave(alias) VALUES(?)",(alias,))
            else: db.execute("DELETE FROM checkpoint_autosave WHERE alias=?",(alias,))
        return {"alias":alias,"autosave":enabled}
    def find(self,query):
        q=unicodedata.normalize("NFKC",text_check(query,100)).casefold()
        def norm(s):return unicodedata.normalize("NFKC",s).casefold()
        rows=self.list_enabled()
        ranked=[]
        for row in rows:
            a,t=norm(row["alias"]),norm(row["title"])
            rank=0 if q in (a,t) else 1 if q in a or q in t else None
            if rank is not None:ranked.append((rank,a,row))
        ranked.sort(key=lambda x:(x[0],x[1]))
        return {"status":"ok","projects":[x[2] for x in ranked[:5]],"more":len(ranked)>5,"reference_only":True}
    def list_local(self):
        with self.store.connect() as db:
            return [dict(row) for row in db.execute("SELECT p.*, EXISTS(SELECT 1 FROM checkpoint_autosave a WHERE a.alias=p.alias) AS autosave FROM checkpoint_projects p ORDER BY alias LIMIT 50")]
    def list_enabled(self):
        with self.store.connect() as db:
            return [dict(row) for row in db.execute("""SELECT p.alias,p.title,p.revision,EXISTS(SELECT 1 FROM checkpoint_autosave a WHERE a.alias=p.alias) AS autosave,h.state,h.created_at
                FROM checkpoint_projects p LEFT JOIN checkpoint_history h ON h.alias=p.alias AND h.revision=p.revision
                WHERE p.enabled=1 ORDER BY p.alias LIMIT 50""")]
    def read(self,alias):
        alias_check(alias)
        with self.store.connect() as db:
            row=db.execute("""SELECT p.alias,p.title,p.revision,EXISTS(SELECT 1 FROM checkpoint_autosave a WHERE a.alias=p.alias) AS autosave,h.state,h.summary,h.next_step,h.blockers,h.created_at
                FROM checkpoint_projects p LEFT JOIN checkpoint_history h ON h.alias=p.alias AND h.revision=p.revision
                WHERE p.enabled=1 AND p.alias=?""",(alias,)).fetchone()
            if row is None: return {"status":"unavailable"}
            return {"status":"ok","checkpoint":dict(row),"reference_only":True,"note":"Saved user-requested summary, not verified current project state."}
    def save(self,alias,expected_revision,state,summary,next_step,blockers="",*,automatic=False):
        alias_check(alias)
        if type(automatic) is not bool: raise ValueError("Invalid save mode")
        if automatic and alias.startswith("research-"): raise ValueError("Use explicit research checkpoints")
        if type(expected_revision) is not int or not 0<=expected_revision<2**63-2: raise ValueError("Invalid revision")
        if state not in STATES: raise ValueError("Invalid state")
        summary=text_check(summary,1800); next_step=text_check(next_step,600,required=state!="done"); blockers=text_check(blockers,600,required=False)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT revision FROM checkpoint_projects WHERE alias=? AND enabled=1",(alias,)).fetchone()
            if row is None: return {"status":"unavailable","saved":False}
            if row["revision"]!=expected_revision: return {"status":"revision_conflict","saved":False,"current_revision":row["revision"]}
            if automatic:
                if not db.execute("SELECT 1 FROM checkpoint_autosave WHERE alias=?",(alias,)).fetchone():
                    return {"status":"autosave_disabled","saved":False}
                previous=db.execute("SELECT state,summary,next_step,blockers FROM checkpoint_history WHERE alias=? AND revision=?",(alias,expected_revision)).fetchone()
                if previous and previous["state"]!="active":
                    return {"status":"explicit_save_required","saved":False}
                if state!="active":return {"status":"explicit_save_required","saved":False}
                if previous and tuple(previous)==(state,summary,next_step,blockers):
                    return {"status":"unchanged","saved":False,"revision":expected_revision}
            revision=expected_revision+1
            db.execute("INSERT INTO checkpoint_history(alias,revision,state,summary,next_step,blockers) VALUES(?,?,?,?,?,?)",(alias,revision,state,summary,next_step,blockers))
            db.execute("UPDATE checkpoint_projects SET revision=? WHERE alias=?",(revision,alias))
            db.execute("DELETE FROM continuation_feedback WHERE alias=?",(alias,))
            db.execute("DELETE FROM checkpoint_history WHERE alias=? AND revision<=?",(alias,revision-HISTORY))
        return {"status":"saved","saved":True,"alias":alias,"revision":revision}
    def history_local(self,alias):
        alias_check(alias)
        with self.store.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM checkpoint_history WHERE alias=? ORDER BY revision DESC LIMIT 20",(alias,))]
    def remove(self,alias,*,confirmed=False):
        alias_check(alias)
        if not confirmed: raise PermissionError("Owner consent required")
        with self.store.connect() as db:
            db.execute("DELETE FROM checkpoint_autosave WHERE alias=?",(alias,))
            db.execute("DELETE FROM diagnostic_cases WHERE alias=?",(alias,))
            db.execute("DELETE FROM research_refusals WHERE alias=?",(alias,))
            db.execute("DELETE FROM research_queries WHERE alias=?",(alias,))
            db.execute("DELETE FROM continuation_feedback WHERE alias=?",(alias,))
            db.execute("DELETE FROM checkpoint_history WHERE alias=?",(alias,))
            return db.execute("DELETE FROM checkpoint_projects WHERE alias=?",(alias,)).rowcount==1

def checkpoint_db(): return config_dir()/"checkpoints.sqlite3"
def local_checkpoints(): return Checkpoints(Store(checkpoint_db()))
def available_projects():
    if not checkpoint_db().is_file(): return []
    return local_checkpoints().list_enabled()
def read_checkpoint(alias):
    if not checkpoint_db().is_file(): return {"status":"unavailable"}
    return local_checkpoints().read(alias)
def save_checkpoint(alias,expected_revision,state,summary,next_step,blockers=""):
    if not checkpoint_db().is_file(): return {"status":"unavailable","saved":False}
    return local_checkpoints().save(alias,expected_revision,state,summary,next_step,blockers)

def find_projects(query):
    if not checkpoint_db().is_file(): return {"status":"ok","projects":[],"reference_only":True}
    return local_checkpoints().find(query)
def autosave_checkpoint(alias,expected_revision,summary,next_step,blockers=""):
    if not checkpoint_db().is_file(): return {"status":"unavailable","saved":False}
    return local_checkpoints().save(alias,expected_revision,"active",summary,next_step,blockers,automatic=True)

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="action",required=True)
    for action in ("register","list","history","enable","disable","remove","autosave-on","autosave-off"):
        a=s.add_parser(action)
        if action!="list": a.add_argument("alias")
        if action=="register": a.add_argument("title")
        if action in ("register","enable","disable","remove","autosave-on","autosave-off"): a.add_argument("--confirm",action="store_true")
    a=p.parse_args(); k=local_checkpoints()
    if a.action=="register": r=k.register(a.alias,a.title,confirmed=a.confirm)
    elif a.action=="list": r=k.list_local()
    elif a.action=="history": r=k.history_local(a.alias)
    elif a.action in ("autosave-on","autosave-off"): r=k.set_autosave(a.alias,a.action=="autosave-on",confirmed=a.confirm)
    elif a.action=="remove": r={"removed":k.remove(a.alias,confirmed=a.confirm)}
    else: r=k.set_enabled(a.alias,a.action=="enable",confirmed=a.confirm)
    print(json.dumps(r,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
