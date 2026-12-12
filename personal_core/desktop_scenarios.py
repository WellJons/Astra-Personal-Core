"""Owner-saved UI templates, never durable execution consent or automatic replay."""
import json
import re
import sys
import unicodedata
from .profile import config_dir
from .store import Store
from .desktop_windows import _windows
from .desktop_batch import parse_steps

MAX_SCENARIOS=80
PLACEHOLDER="{{input}}"
BASE={"executes":False,"automatic_replay":False,"execution_authorized":False}
def norm(value):
    return unicodedata.normalize("NFKC",value).casefold().replace("ё","е")
def clean(value,limit,required=True):
    if not isinstance(value,str) or len(value)>limit or any(ord(c)<32 or ord(c)==127 for c in value) or (required and not value.strip()):
        raise ValueError("Invalid scenario metadata")
    return value.strip()
def alias_check(alias):
    if not isinstance(alias,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}",alias):raise ValueError("Invalid alias")
    return alias
def exe_check(exe):
    exe=clean(exe,160)
    if not exe.lower().endswith(".exe") or any(c in exe for c in '\\/:*?"<>|') or exe in (".",".."):
        raise ValueError("Exact executable basename required")
    return exe
def revision_check(revision):
    if type(revision) is not int or not 1<=revision<2**63-2:raise ValueError("Invalid revision")
def template_steps(value):
    steps=parse_steps(value)
    for step in steps:
        if step["action"] in ("set_text","expect_value") and step["text"]!=PLACEHOLDER:
            raise ValueError("Use {{input}} rather than storing literal text")
        if any(PLACEHOLDER in step.get(k,"") for k in ("name","automation_id","parent_name","region")):
            raise ValueError("Do not substitute control selectors")
    return steps

class Scenarios:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS desktop_scenarios(
                alias TEXT PRIMARY KEY, title TEXT NOT NULL, exe TEXT NOT NULL,
                steps_json TEXT NOT NULL, revision INTEGER NOT NULL,
                successes INTEGER NOT NULL DEFAULT 0, failures INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            db.execute("CREATE TABLE IF NOT EXISTS desktop_scenario_clock(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO desktop_scenario_clock VALUES(1,0)")
            db.execute("UPDATE desktop_scenario_clock SET revision=MAX(revision,COALESCE((SELECT MAX(revision) FROM desktop_scenarios),0)) WHERE id=1")
    def save(self,alias,title,exe,steps_json,expected_revision=0,confirmed=False):
        if confirmed is not True:return {"status":"explicit_request_required",**BASE}
        alias_check(alias);title=clean(title,100);exe=exe_check(exe)
        steps=template_steps(steps_json)
        if type(expected_revision) is not int or not 0<=expected_revision<2**63-2:raise ValueError("Invalid revision")
        payload=json.dumps(steps,ensure_ascii=False,separators=(",",":"))
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT revision FROM desktop_scenarios WHERE alias=?",(alias,)).fetchone()
            rev=row["revision"] if row else 0
            if rev!=expected_revision:return {"status":"revision_conflict","revision":rev,**BASE}
            if not row and db.execute("SELECT COUNT(*) FROM desktop_scenarios").fetchone()[0]>=MAX_SCENARIOS:
                return {"status":"scenario_limit",**BASE}
            clock=db.execute("SELECT revision FROM desktop_scenario_clock WHERE id=1").fetchone()[0]
            if clock>=2**63-3:return {"status":"revision_limit",**BASE}
            new_revision=clock+1
            db.execute("UPDATE desktop_scenario_clock SET revision=? WHERE id=1",(new_revision,))
            db.execute("""INSERT INTO desktop_scenarios(alias,title,exe,steps_json,revision) VALUES(?,?,?,?,?)
                ON CONFLICT(alias) DO UPDATE SET title=excluded.title,exe=excluded.exe,steps_json=excluded.steps_json,
                revision=excluded.revision,successes=0,failures=0,updated_at=CURRENT_TIMESTAMP""",(alias,title,exe,payload,new_revision))
        return {"status":"saved","alias":alias,"revision":new_revision,"step_count":len(steps),**BASE}
    def catalog(self,query=""):
        terms=norm(clean(query,120,False)).split()
        with self.store.connect() as db:
            rows=db.execute("SELECT * FROM desktop_scenarios ORDER BY alias LIMIT ?",(MAX_SCENARIOS,)).fetchall()
        found=[]
        for row in rows:
            if not all(t in norm(" ".join((row["alias"],row["title"],row["exe"]))) for t in terms):continue
            steps=template_steps(row["steps_json"])
            found.append({k:row[k] for k in ("alias","title","exe","revision","successes","failures","updated_at")}|
                         {"step_count":len(steps),"needs_input":any(s["action"] in ("set_text","expect_value") for s in steps)})
        return {"status":"ok","scenarios":found[:12],"more":len(found)>12,"total_matches":len(found),**BASE}
    def prepare(self,alias,input_text="",*,platform=None,inventory=None):
        alias_check(alias)
        if not isinstance(input_text,str) or len(input_text)>500 or any(ord(c)<32 or ord(c)==127 for c in input_text):
            raise ValueError("Invalid literal input")
        with self.store.connect() as db:
            row=db.execute("SELECT * FROM desktop_scenarios WHERE alias=?",(alias,)).fetchone()
        if row is None:return {"status":"not_found",**BASE}
        steps=template_steps(row["steps_json"])
        needs_input=any(s["action"] in ("set_text","expect_value") for s in steps)
        if needs_input and not input_text.strip():return {"status":"input_required","alias":alias,**BASE}
        if not needs_input and input_text:raise ValueError("Unexpected input")
        if (sys.platform if platform is None else platform)!="win32":return {"status":"unsupported",**BASE}
        packet=(inventory or _windows)()
        candidates=[r for r in packet["rows"] if norm(r.get("exe") or "")==norm(row["exe"]) and r.get("foreground")
                    and r.get("visible_flag") and not r.get("minimized") and r.get("cloaked") is not True]
        if len(candidates)!=1:return {"status":"target_not_foreground","exe":row["exe"],**BASE}
        window=candidates[0]
        if needs_input:
            steps=[{**s,"text":input_text} if s["action"] in ("set_text","expect_value") else s for s in steps]
        encoded=json.dumps(steps,ensure_ascii=False,separators=(",",":"))
        parse_steps(encoded)
        return {"status":"preview","alias":alias,"revision":row["revision"],"exe":row["exe"],
                "hwnd":window["hwnd"],"pid":window["pid"],"steps_json":encoded,"step_count":len(steps),
                "successes":row["successes"],"failures":row["failures"],"needs_input":needs_input,
                "review_required":True,"execution_tool":"personal_desktop_batch",**BASE,
                "note":"Preview only. Confirm current user intent, inspect current UI, use fresh exact controls and native approvals. Counts are reported outcomes, not provider proof. Do not replay a failed or uncertain sequence."}
    def feedback(self,alias,revision,outcome,confirmed=False):
        if confirmed is not True:return {"status":"explicit_request_required",**BASE}
        alias_check(alias);revision_check(revision)
        if outcome not in ("success","failure","remove"):raise ValueError("Invalid feedback")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT revision FROM desktop_scenarios WHERE alias=?",(alias,)).fetchone()
            if not row:return {"status":"not_found",**BASE}
            if row["revision"]!=revision:return {"status":"revision_conflict","revision":row["revision"],**BASE}
            if outcome=="remove":
                db.execute("DELETE FROM desktop_scenarios WHERE alias=?",(alias,))
                return {"status":"removed",**BASE}
            db.execute("UPDATE desktop_scenarios SET successes=successes+?,failures=failures+? WHERE alias=?",
                       (int(outcome=="success"),int(outcome=="failure"),alias))
        return {"status":"recorded","outcome":outcome,"independently_verified":False,**BASE}

def local_scenarios():
    return Scenarios(Store(config_dir()/"core.sqlite3"))
