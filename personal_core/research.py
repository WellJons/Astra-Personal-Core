"""Resumable research using the existing owner-enabled checkpoint store."""
import json
from urllib.parse import urlsplit
from .checkpoints import read_checkpoint,save_checkpoint,text_check,alias_check
from .evidence import parse

PREFIX="research-"
MARKER="research_v1"
REASONS=("in_progress","timeout","quota","user_pause","complete","error")
def conversation_policy():
    return {"style":"native","natural_followup":True,"avoid_empty_signoff":True,
            "guidance":"Keep the native warm persona. In conversation, respond naturally to the user's topic, with a relevant follow-up when useful; do not force a question or prolong a completed task. In unfinished work, continue within the current authorized turn when possible, report useful partial results and an explicit next step if blocked. Respect a request to stop."}
def research_plan(goal):
    return {"status":"ok","goal":text_check(goal,300),"stages":[
        "Define answer criteria and the most important unknowns.",
        "Search a small batch using the native provider; prioritize primary sources.",
        "Record findings, consulted links and unresolved questions before the next batch if persistence is authorized.",
        "Check conflicting evidence and cover remaining questions.",
        "Deliver findings with sources and disclose any gaps."],
        "on_timeout":"Return partial findings; resume from saved checkpoint on user request.",
        "on_quota":"Report quota; respect provider retry guidance. Use only a configured authorized fallback.",
        "executes":False,"auto_retry":False}
def validate_alias(alias):
    alias_check(alias)
    if not alias.startswith(PREFIX): raise ValueError("Use a dedicated research- alias")
def source_url(value):
    value=text_check(value,300)
    try: u=urlsplit(value); port=u.port
    except ValueError as exc: raise ValueError("Invalid source URL") from exc
    if u.scheme not in ("http","https") or not u.hostname or u.username is not None or u.password is not None or any(c.isspace() for c in value):
        raise ValueError("Invalid public source URL")
    return value
def validate(data):
    if not isinstance(data,dict) or set(data)!={"goal","findings","sources","pending","stop_reason"}: raise ValueError("Invalid research fields")
    reason=data["stop_reason"]
    if reason not in REASONS: raise ValueError("Invalid stop reason")
    out={"goal":text_check(data["goal"],300),"findings":text_check(data["findings"],800,required=False),
         "pending":text_check(data["pending"],500,required=reason!="complete"),"stop_reason":reason}
    if reason=="complete" and out["pending"]: raise ValueError("Unresolved questions remain")
    if not isinstance(data["sources"],list) or len(data["sources"])>6: raise ValueError("Invalid source list")
    out["sources"]=list(dict.fromkeys(source_url(x) for x in data["sources"]))
    return out
def save_research(alias,expected_revision,progress_json):
    validate_alias(alias)
    data=validate(parse(progress_json))
    payload=json.dumps({"kind":MARKER,**data},ensure_ascii=False,separators=(",",":"))
    if len(payload)>1800: raise ValueError("Shorten checkpoint to fit 1800 characters")
    current=read_checkpoint(alias)
    if current.get("status")!="ok": return {"status":"unavailable","saved":False}
    row=current["checkpoint"]
    if row["revision"]!=expected_revision: return {"status":"revision_conflict","saved":False,"current_revision":row["revision"]}
    if row["revision"]:
        try: old=json.loads(row["summary"])
        except (TypeError,ValueError): return {"status":"not_research_project","saved":False}
        if not isinstance(old,dict) or old.get("kind")!=MARKER: return {"status":"not_research_project","saved":False}
    reason=data["stop_reason"]
    state={"complete":"done","user_pause":"paused","timeout":"blocked","quota":"blocked","error":"blocked","in_progress":"active"}[reason]
    return save_checkpoint(alias,expected_revision,state,payload,data["pending"],reason)
def resume_research(alias):
    validate_alias(alias)
    current=read_checkpoint(alias)
    if current.get("status")!="ok": return {"status":"unavailable"}
    row=current["checkpoint"]
    if not row["revision"]: return {"status":"empty","revision":0}
    try:
        data=json.loads(row["summary"])
        if not isinstance(data,dict) or data.pop("kind",None)!=MARKER: raise ValueError("Not research")
        data=validate(data)
    except (ValueError,TypeError): return {"status":"not_research_project"}
    return {"status":"ok","revision":row["revision"],"progress":data,"reference_only":True,"auto_retry":False,"independently_verified":False}
