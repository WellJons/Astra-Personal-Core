"""Read-only recovery of one selected research project and its saved journal."""
import json
from collections import Counter
from .checkpoints import checkpoint_db,local_checkpoints
from .research import validate_alias,MARKER,validate
from .research_journal import decode, PAGE

def recovery_packet(cp,alias):
    validate_alias(alias)
    with cp.store.connect() as db:
        db.execute("BEGIN")
        row=db.execute("""SELECT p.revision,h.state,h.summary,h.created_at FROM checkpoint_projects p
            LEFT JOIN checkpoint_history h ON h.alias=p.alias AND h.revision=p.revision
            WHERE p.enabled=1 AND p.alias=?""",(alias,)).fetchone()
        if row is None:return {"status":"unavailable"}
        if not row["revision"]:return {"status":"empty","revision":0}
        try:
            progress=json.loads(row["summary"])
            if not isinstance(progress,dict) or progress.pop("kind",None)!=MARKER:raise ValueError()
            progress=validate(progress)
        except (ValueError,TypeError):return {"status":"not_research_project"}
        rows=db.execute("SELECT query,state,revision,created_at FROM research_queries WHERE alias=? ORDER BY created_at DESC,query_key LIMIT 30",(alias,)).fetchall()
        saved=db.execute("SELECT * FROM research_queries WHERE alias=? AND state='complete' ORDER BY created_at DESC,query_key LIMIT ?",(alias,PAGE)).fetchall()
        saved_results=[decode(r) for r in saved]
        counts=Counter(r["state"] for r in rows)
        # A pending record could still be running in another process; never replay it.
        queries=[dict(r) for r in rows]
    completed=[q["query"] for q in queries if q["state"]=="complete"]
    uncertain=[q["query"] for q in queries if q["state"] in ("pending","uncertain","unavailable")]
    refused=[q["query"] for q in queries if q["state"] in ("quota","rate_limited","auth","not_configured")]
    reason=progress["stop_reason"]
    next_action={
        "in_progress":"read_saved_results_then_continue",
        "timeout":"read_saved_results_then_explicitly_resume",
        "quota":"read_saved_results_and_check_provider",
        "error":"read_saved_results_and_diagnose_error",
        "user_pause":"wait_for_explicit_resume",
        "complete":"deliver_saved_findings",
    }[reason]
    return {"status":"ok","alias":alias,"revision":row["revision"],"state":row["state"],"progress":progress,
            "saved_at_utc":row["created_at"],"query_counts":dict(counts),"queries":queries,
            "saved_results":saved_results,"more_completed_results":len(completed)>len(saved_results),
            "journal_tool":"personal_research_journal","lookup_tool":"personal_research_lookup","source_review_tool":"personal_research_sources","reference_only":True,"network_called":False,"auto_retry":False,
            "resume_plan":{"next_action":next_action,"completed_queries":completed,"uncertain_queries":uncertain,
                           "refused_queries":refused,"new_search_requires_active_checkpoint":row["state"]!="active",
                           "batch_tool":"personal_research_batch","refusal_retry_tool":"personal_research_retry",
                           "reactivate_tool":"personal_research_reactivate" if reason in ("timeout","user_pause","quota","error") else None},
            "note":"Reuse included saved results first; retrieve additional relevant records by exact query or page before searching again. Pending or uncertain requests may have been billed or still be running. Do not retry automatically. Search snippets are not verified findings."}

def recover_research(alias):
    if not checkpoint_db().is_file():return {"status":"unavailable"}
    return recovery_packet(local_checkpoints(),alias)
