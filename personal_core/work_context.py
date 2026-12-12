"""Read-only project recovery and explicit search of owner-enabled saved summaries."""
import sqlite3
import unicodedata
from .checkpoints import checkpoint_db,local_checkpoints,text_check
from .continuation import Continuation
from .recovery import recovery_packet
from .knowledge import search_published
from .diagnostic_cases import case_catalog

FIELDS=("state","summary","next_step","blockers")
BASE={"reference_only":True,"network_called":False,"auto_resume":False,"executes":False}

def norm(value):
    return " ".join(unicodedata.normalize("NFKC",value or "").casefold().replace("ё","е").split())

def search_projects(cp,query):
    query=norm(text_check(query,100))
    terms=query.split()
    if not terms:raise ValueError("Empty search")
    with cp.store.connect() as db:
        rows=db.execute("""SELECT p.alias,p.title,p.revision,h.state,h.summary,h.next_step,h.blockers,h.created_at
            FROM checkpoint_projects p JOIN checkpoint_history h ON p.alias=h.alias AND p.revision=h.revision
            WHERE p.enabled=1 AND p.alias NOT LIKE 'research-%' ORDER BY p.alias LIMIT 50""").fetchall()
    found=[]
    for row in rows:
        fields={key:norm(row[key]) for key in ("alias","title","summary","next_step","blockers")}
        if not all(any(term in value for value in fields.values()) for term in terms):continue
        matched=[key for key,value in fields.items() if any(term in value for term in terms)]
        rank=(int(query==fields["alias"] or query==fields["title"]),
              sum(query in value for value in fields.values()),
              sum(term in fields["summary"] or term in fields["blockers"] for term in terms))
        item={key:row[key] for key in ("alias","title","revision","state","created_at")}
        item["matched_fields"]=matched
        found.append((rank,item))
    found.sort(key=lambda pair:(pair[0],pair[1]["created_at"],pair[1]["alias"]),reverse=True)
    return {"status":"ok","projects":[item for _,item in found[:5]],"more":len(found)>5,
            "searches":"latest_enabled_nonresearch_checkpoints","scope_inferred":False,**BASE}

def project_history(cp,checkpoint,limit):
    alias=checkpoint["alias"]
    with cp.store.connect() as db:
        db.execute("BEGIN")
        current=db.execute("""SELECT p.alias,p.title,p.revision,h.state,h.summary,h.next_step,h.blockers,h.created_at
          FROM checkpoint_projects p JOIN checkpoint_history h ON p.alias=h.alias AND p.revision=h.revision
          WHERE p.enabled=1 AND p.alias=?""",(alias,)).fetchone()
        if current is None:return {"status":"unavailable"}
        if any(current[k]!=checkpoint[k] for k in current.keys()):
            return {"status":"revision_changed","current_revision":current["revision"]}
        rows=db.execute("""SELECT revision,state,summary,next_step,blockers,created_at FROM checkpoint_history
            WHERE alias=? AND revision<? ORDER BY revision DESC LIMIT ?""",(alias,current["revision"],limit+1)).fetchall()
    newer=current
    history=[]
    for old in rows[:limit]:
        history.append({**dict(old),"changed_in_newer_revision":[key for key in FIELDS if old[key]!=newer[key]],
                        "newer_revision":newer["revision"]})
        newer=old
    return {"status":"ok","history":history,"more":len(rows)>limit}

def work_context(cp,query,history_limit=2,lesson_scope="",lesson_query=""):
    text_check(query,100)
    if type(history_limit) is not int or not 0<=history_limit<=5:raise ValueError("Invalid history limit")
    if lesson_scope not in ("","work","development"):raise ValueError("Invalid lesson scope")
    lesson_query=text_check(lesson_query,200,required=False)
    if bool(lesson_scope)!=bool(lesson_query):raise ValueError("Provide both explicit lesson scope and query, or neither")
    selected=Continuation(cp).resolve(query)
    if selected["status"]!="matched":return {**selected,**BASE}
    current=selected["checkpoint"]
    if current["alias"].startswith("research-"):
        packet=recovery_packet(cp,current["alias"])
        if packet.get("status")!="ok":return {"status":packet.get("status","unavailable"),**BASE}
        if packet["revision"]!=current["revision"] or packet["progress"]!=current["progress"] or packet["saved_at_utc"]!=current["created_at"]:
            return {"status":"revision_changed",**BASE}
        return {**selected,"research":packet,"history":{"status":"use_research_journal"},"lessons":{"status":"not_requested","matches":[]},**BASE}
    timeline=project_history(cp,current,history_limit)
    if timeline["status"]!="ok":return {**timeline,**BASE}
    lessons={"status":"not_requested","matches":[]}
    if lesson_query:
        try:lessons={**search_published(lesson_scope,lesson_query),"status":"ok"}
        except (ValueError,OSError,RuntimeError,sqlite3.Error):lessons={"status":"unavailable","matches":[]}
    try:cases=case_catalog(cp,current["alias"])
    except (ValueError,OSError,RuntimeError,sqlite3.Error):cases={"status":"unavailable","cases":[]}
    return {**selected,"history":timeline,"lessons":lessons,"diagnostic_cases":cases,**BASE,
            "note":"Latest checkpoint takes priority over historical summaries. Changed fields are not evidence of actual execution. Use explicitly scoped published lessons only as reference; never repeat failed remedies blindly. No state was changed."}

def recover_work(query,history_limit=2,lesson_scope="",lesson_query=""):
    if not checkpoint_db().is_file():return {"status":"not_found",**BASE}
    return work_context(local_checkpoints(),query,history_limit,lesson_scope,lesson_query)

def find_work(query):
    text_check(query,100)
    if not checkpoint_db().is_file():return {"status":"ok","projects":[],"more":False,**BASE}
    return search_projects(local_checkpoints(),query)
