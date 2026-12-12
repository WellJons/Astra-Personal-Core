"""Durable, explicit project research records, distinct from the host's native search cache."""
import asyncio
import hashlib
import json
import sqlite3
import uuid
from types import SimpleNamespace
from .checkpoints import checkpoint_db,local_checkpoints,text_check
from .research import validate_alias,MARKER,validate,source_url

MAX_QUERIES=30
PAGE=3
RETRYABLE_REFUSALS=("quota","rate_limited","auth")
MAX_REFUSAL_RETRIES=2
def query_text(query):
    q=text_check(query,300)
    if any(ord(c)<32 or ord(c)==127 for c in q):raise ValueError("Invalid query")
    return " ".join(q.split())
def query_key(q):return hashlib.sha256(q.encode("utf-8")).hexdigest()
def decode(row):
    d=dict(row);d["results"]=json.loads(d.pop("results_json"))
    d.pop("request_id",None);d.pop("query_key",None)
    return d

class ResearchJournal:
    def __init__(self,checkpoints):self.cp=checkpoints
    def reserve(self,alias,revision,query,*,read_only=False,retry_refused=False):
        validate_alias(alias)
        if type(revision) is not int or not 1<=revision<=2**63-1:raise ValueError("Save the research plan first")
        q=query_text(query);key=query_key(q)
        with self.cp.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("""SELECT p.revision,h.state,h.summary FROM checkpoint_projects p
                JOIN checkpoint_history h ON h.alias=p.alias AND h.revision=p.revision
                WHERE p.alias=? AND p.enabled=1""",(alias,)).fetchone()
            if row is None:return {"status":"unavailable"}
            if row["revision"]!=revision:return {"status":"revision_conflict"}
            try:
                progress=json.loads(row["summary"])
                if progress.pop("kind",None)!=MARKER:raise ValueError()
                progress=validate(progress)
            except (ValueError,TypeError,AttributeError):return {"status":"not_research_project"}
            old=db.execute("SELECT * FROM research_queries WHERE alias=? AND query_key=?",(alias,key)).fetchone()
            if old and not retry_refused:return {"status":"existing","record":decode(old),"network_called":False,"reference_only":True}
            if retry_refused and (not old or old["state"] not in RETRYABLE_REFUSALS):
                return {"status":"retry_not_allowed","record":decode(old) if old else None,"network_called":False}
            if row["state"]!="active" or progress["stop_reason"]!="in_progress":
                return {"status":"research_not_active","network_called":False}
            if retry_refused:
                count=db.execute("SELECT COUNT(*) FROM research_refusals WHERE alias=? AND query_key=?",(alias,key)).fetchone()[0]
                if count>=MAX_REFUSAL_RETRIES:return {"status":"retry_limit","network_called":False}
                if read_only:return {"status":"retry_ready","network_called":False,"previous_state":old["state"],"retry_number":count+1}
                ident=uuid.uuid4().hex
                db.execute("INSERT INTO research_refusals(alias,query_key,attempt,state,revision,original_created_at) VALUES(?,?,?,?,?,?)",
                           (alias,key,count+1,old["state"],old["revision"],old["created_at"]))
                db.execute("""UPDATE research_queries SET request_id=?,state='pending',results_json='[]',
                    revision=?,created_at=CURRENT_TIMESTAMP WHERE alias=? AND query_key=?""",(ident,revision,alias,key))
                return {"status":"reserved","request_id":ident,"query":q,"retry_number":count+1}
            if read_only:return {"status":"not_cached","network_called":False}
            if db.execute("SELECT COUNT(*) FROM research_queries WHERE alias=?",(alias,)).fetchone()[0]>=MAX_QUERIES:
                return {"status":"journal_full"}
            ident=uuid.uuid4().hex
            db.execute("INSERT INTO research_queries(alias,query_key,request_id,query,state,revision) VALUES(?,?,?,?,'pending',?)",(alias,key,ident,q,revision))
        return {"status":"reserved","request_id":ident,"query":q}
    def finish(self,alias,ident,state,results):
        if state not in ("complete","quota","rate_limited","auth","not_configured","unavailable","uncertain"):raise ValueError("Invalid state")
        payload=json.dumps(results,ensure_ascii=False,separators=(",",":"))
        with self.cp.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # No stale result may be attached to a removed/recreated project.
            if db.execute("""UPDATE research_queries SET state=?,results_json=?
                WHERE alias=? AND request_id=? AND state='pending'
                AND EXISTS(SELECT 1 FROM checkpoint_projects WHERE alias=? AND enabled=1)""",(state,payload,alias,ident,alias)).rowcount!=1:
                return {"status":"not_saved","saved":False}
            row=db.execute("SELECT * FROM research_queries WHERE alias=? AND request_id=?",(alias,ident)).fetchone()
            return {"status":"saved","saved":True,"record":decode(row),"reference_only":True}
    def lookup(self,alias,query):
        validate_alias(alias)
        key=query_key(query_text(query))
        with self.cp.store.connect() as db:
            db.execute("BEGIN")
            if not db.execute("SELECT 1 FROM checkpoint_projects WHERE alias=? AND enabled=1",(alias,)).fetchone():
                return {"status":"unavailable","network_called":False}
            row=db.execute("SELECT * FROM research_queries WHERE alias=? AND query_key=?",(alias,key)).fetchone()
            if row is None:return {"status":"not_found","network_called":False}
            history=[dict(r) for r in db.execute("SELECT attempt,state,revision,original_created_at,retried_at FROM research_refusals WHERE alias=? AND query_key=? ORDER BY attempt",(alias,key))]
            return {"status":"ok","record":decode(row),"prior_refusals":history,"reference_only":True,"network_called":False}

    def page(self,alias,offset=0):
        validate_alias(alias)
        if type(offset) is not int or not 0<=offset<=MAX_QUERIES:raise ValueError("Invalid offset")
        with self.cp.store.connect() as db:
            if not db.execute("SELECT 1 FROM checkpoint_projects WHERE alias=? AND enabled=1",(alias,)).fetchone():return {"status":"unavailable","records":[]}
            rows=db.execute("SELECT * FROM research_queries WHERE alias=? ORDER BY created_at DESC,query_key LIMIT ? OFFSET ?",(alias,PAGE+1,offset)).fetchall()
        return {"status":"ok","records":[decode(r) for r in rows[:PAGE]],"next_offset":offset+PAGE if len(rows)>PAGE else None,"reference_only":True,"network_called":False}
    def local_records(self,alias):
        validate_alias(alias)
        with self.cp.store.connect() as db:
            return [decode(r) for r in db.execute("SELECT * FROM research_queries WHERE alias=? ORDER BY created_at DESC,query_key LIMIT ?",(alias,MAX_QUERIES))]

def journal_page(alias,offset=0):
    try:
        if not checkpoint_db().is_file():return {"status":"unavailable","records":[]}
        return ResearchJournal(local_checkpoints()).page(alias,offset)
    except (ValueError,OSError,sqlite3.Error):return {"status":"unavailable","records":[]}

def journal_lookup(alias,query):
    try:
        if not checkpoint_db().is_file():return {"status":"unavailable","network_called":False}
        return ResearchJournal(local_checkpoints()).lookup(alias,query)
    except (ValueError,OSError,sqlite3.Error):return {"status":"unavailable","network_called":False}

async def journal_search(provider,alias,revision,query,*,retry_refused=False):
    try:
        if not checkpoint_db().is_file():return {"status":"unavailable","saved":False}
        j=await asyncio.to_thread(lambda:ResearchJournal(local_checkpoints()))
        # Read saved results first, including during provider outages or paused research.
        cached=await asyncio.to_thread(lambda:j.reserve(alias,revision,query,read_only=True,retry_refused=retry_refused))
        if cached["status"] not in ("not_cached","retry_ready"):return cached
        # No reservation or charge when the owner has not configured the provider.
        status=provider.status()
        if not status["configured"]:return {"status":"provider_not_configured","saved":False,"network_called":False}
        if status["in_flight"]:return {"status":"provider_busy","saved":False,"network_called":False}
        if status.get("auth_refused"):return {"status":"provider_auth_refused","saved":False,"network_called":False}
        if status.get("cooldown_seconds",0)>0:
            return {"status":"provider_cooldown","saved":False,"network_called":False,"retry_after_secs":status["cooldown_seconds"]}
        r=await asyncio.to_thread(j.reserve,alias,revision,query,retry_refused=retry_refused)
        if r["status"]!="reserved":return r
        ident=r["request_id"]
        try:
            answer=await provider.search(SimpleNamespace(query=r["query"],count=5,freshness="",country="",language=""))
            if isinstance(answer,list):
                results=[]
                for hit in answer[:5]:
                    try:url=source_url(hit.url)
                    except (ValueError,AttributeError):continue
                    results.append({"title":str(hit.title)[:300],"url":url,"snippet":str(hit.snippet or "")[:800]})
                state="complete"
            else:
                code=getattr(answer,"error_code","unavailable")
                state=str(getattr(code,"value",code))
                if state not in ("quota","rate_limited","auth","not_configured","unavailable"):state="unavailable"
                results=[]
            saved=await asyncio.to_thread(j.finish,alias,ident,state,results)
            saved["provider_invoked"]=True
            saved["network_called"]=True
            if retry_refused:saved["retry_number"]=r["retry_number"]
            if state in ("quota","rate_limited"):
                saved["retry_after_secs"]=max(0,int(provider.status().get("cooldown_seconds",0)))
            return saved
        except asyncio.CancelledError:
            # The reserved row persists even if cancellation interrupts cleanup.
            # Do not repeat a possibly billable search.
            try:await asyncio.shield(asyncio.to_thread(j.finish,alias,ident,"uncertain",[]))
            except (OSError,sqlite3.Error,ValueError):pass
            raise
        except Exception:
            saved=await asyncio.to_thread(j.finish,alias,ident,"uncertain",[])
            saved["provider_invoked"]=True
            saved["network_called"]=True
            return saved
    except (OSError,sqlite3.Error,ValueError,TypeError):
        return {"status":"unavailable","saved":False}


async def retry_refused_query(provider,alias,revision,query,confirmed=False):
    if confirmed is not True:
        return {"status":"explicit_request_required","saved":False,"network_called":False}
    return await journal_search(provider,alias,revision,query,retry_refused=True)


async def journal_batch(provider,alias,revision,queries_json):
    """Run at most two explicitly authorized distinct queries; persist each before the next."""
    try:
        if not isinstance(queries_json,str) or len(queries_json)>2000:raise ValueError()
        queries=json.loads(queries_json)
        if not isinstance(queries,list) or not 1<=len(queries)<=2:raise ValueError()
        queries=[query_text(q) for q in queries]
        if len(set(queries))!=len(queries):raise ValueError()
        validate_alias(alias)
        if type(revision) is not int or not 1<=revision<=2**63-1:raise ValueError()
    except (TypeError,ValueError):
        return {"status":"invalid_request","results":[],"pending":[],"auto_retry":False}
    results=[]
    network_called=False
    queries_attempted=0
    cached_queries=0
    for index,query in enumerate(queries):
        result=await journal_search(provider,alias,revision,query)
        results.append({"query":query,**result})
        invoked=result.get("provider_invoked") is True or result.get("network_called") is True
        network_called=network_called or invoked
        queries_attempted+=1 if invoked else 0
        record=result.get("record") or {}
        if result.get("status")=="existing":
            cached_queries+=1
        if result.get("status") not in ("saved","existing") or record.get("state")!="complete":
            # A preflight refusal did not reserve or invoke this query: keep it in
            # the pending suffix. Existing pending/uncertain rows must never replay.
            current_unstarted=not invoked and not record
            pending=queries[index:] if current_unstarted else queries[index+1:]
            return {"status":"stopped","results":results,"pending":pending,
                    "stop_reason":record.get("state") or result.get("status"),
                    "retry_after_secs":result.get("retry_after_secs",0),"auto_retry":False,
                    "network_called":network_called,"queries_attempted":queries_attempted,
                    "cached_queries":cached_queries}
    return {"status":"complete","results":results,"pending":[],"auto_retry":False,
            "reference_only":True,"network_called":network_called,
            "queries_attempted":queries_attempted,"cached_queries":cached_queries}
