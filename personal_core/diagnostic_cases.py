"""Explicit saved diagnostic observations; no probes, raw logs or credentials."""
import json
from datetime import datetime,timezone
from .checkpoints import alias_check,checkpoint_db,local_checkpoints
from .evidence import assess,parse

MAX_CASES=12
BASE={"network_called":False,"executes":False,"independently_measured":False,"root_cause_confirmed":False}

def _stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _project(db,alias):
    return db.execute("SELECT revision FROM checkpoint_projects WHERE enabled=1 AND alias=?",(alias,)).fetchone()

def _row(db,alias,case_id):
    return db.execute("SELECT * FROM diagnostic_cases WHERE alias=? AND case_id=?",(alias,case_id)).fetchone()

def _packet(row,project_revision):
    data=json.loads(row["observations_json"])
    values={key:value["result"] for key,value in data.items()}
    return {"status":"ok","alias":row["alias"],"case_id":row["case_id"],"topic":row["topic"],
            "revision":row["revision"],"checkpoint_revision":row["checkpoint_revision"],
            "current_checkpoint_revision":project_revision,
            "project_changed_since_save":project_revision!=row["checkpoint_revision"],
            "observations":data,"assessment":assess(row["topic"],values),"updated_at":row["updated_at"],**BASE,
            "note":"Historical reported observations for this exact case; verify applicability, endpoint and timing before reuse. No measurements were performed."}

def case_catalog(cp,alias):
    alias_check(alias)
    if alias.startswith("research-"):raise ValueError("Use a non-research project")
    with cp.store.connect() as db:
        db.execute("BEGIN")
        project=_project(db,alias)
        if project is None:return {"status":"unavailable","cases":[],**BASE}
        rows=db.execute("SELECT case_id,topic,revision,checkpoint_revision,updated_at FROM diagnostic_cases WHERE alias=? ORDER BY updated_at DESC,case_id LIMIT ?",(alias,MAX_CASES)).fetchall()
        return {"status":"ok","cases":[{**dict(row),"project_changed_since_save":row["checkpoint_revision"]!=project["revision"]} for row in rows],**BASE}

def manage_case(cp,alias,case_id,action="read",topic="",observations_json="{}",expected_revision=0,confirmed=False):
    alias_check(alias);alias_check(case_id)
    if alias.startswith("research-"):raise ValueError("Use a non-research project")
    if action not in ("read","save","remove"):raise ValueError("Invalid action")
    if action!="read":
        if confirmed is not True:return {"status":"explicit_request_required","changed":False,**BASE}
        if type(expected_revision) is not int or not 0<=expected_revision<2**63-2:raise ValueError("Invalid revision")
    if action=="save":
        incoming=parse(observations_json)
        assess(topic,incoming)
        if not incoming:raise ValueError("Provide at least one actual observation")
    with cp.store.connect() as db:
        db.execute("BEGIN" if action=="read" else "BEGIN IMMEDIATE")
        project=_project(db,alias)
        if project is None:return {"status":"unavailable","changed":False,**BASE}
        row=_row(db,alias,case_id)
        if action=="read":
            return _packet(row,project["revision"]) if row else {"status":"not_found",**BASE}
        rev=row["revision"] if row else 0
        if rev!=expected_revision:return {"status":"revision_conflict","current_revision":rev,"changed":False,**BASE}
        if action=="remove":
            if not row:return {"status":"not_found","changed":False,**BASE}
            db.execute("DELETE FROM diagnostic_cases WHERE alias=? AND case_id=?",(alias,case_id))
            return {"status":"removed","changed":True,**BASE}
        if row and row["topic"]!=topic:return {"status":"topic_conflict","changed":False,**BASE}
        if not row and db.execute("SELECT COUNT(*) FROM diagnostic_cases WHERE alias=?",(alias,)).fetchone()[0]>=MAX_CASES:
            return {"status":"case_limit","changed":False,**BASE}
        data=json.loads(row["observations_json"]) if row else {}
        now=_stamp()
        for key,value in incoming.items():data[key]={"result":value,"reported_at_utc":now}
        assess(topic,{key:value["result"] for key,value in data.items()})
        payload=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))
        db.execute("""INSERT INTO diagnostic_cases VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(alias,case_id) DO UPDATE SET revision=excluded.revision,
            checkpoint_revision=excluded.checkpoint_revision,observations_json=excluded.observations_json,
            updated_at=excluded.updated_at""",(alias,case_id,topic,rev+1,project["revision"],payload,now))
        return {**_packet(_row(db,alias,case_id),project["revision"]),"status":"saved","changed":True}

def local_case(alias,case_id,action="read",topic="",observations_json="{}",expected_revision=0,confirmed=False):
    if not checkpoint_db().is_file():return {"status":"unavailable","changed":False,**BASE}
    return manage_case(local_checkpoints(),alias,case_id,action,topic,observations_json,expected_revision,confirmed)

def local_case_catalog(alias):
    if not checkpoint_db().is_file():return {"status":"unavailable","cases":[],**BASE}
    return case_catalog(local_checkpoints(),alias)
