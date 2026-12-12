"""Resumable research using the existing owner-enabled checkpoint store."""
import json
from urllib.parse import urlsplit
from .checkpoints import read_checkpoint,save_checkpoint,text_check,alias_check
from .evidence import parse

PREFIX="research-"
MARKER="research_v1"
REASONS=("in_progress","timeout","quota","user_pause","complete","error")
def conversation_policy(preferences=None):
    """Model-facing guidance only; this cannot change host deadlines or inject context."""
    prefs=preferences if isinstance(preferences,dict) else {}
    continuation=prefs.get("work_continuation","same_turn")
    if continuation not in ("same_turn","checkpoint_first"): continuation="same_turn"
    initiative=prefs.get("initiative","suggest")
    if initiative not in ("suggest","on_request"): initiative="suggest"
    commands=prefs.get("commands","single_line")
    if commands not in ("single_line","normal"): commands="single_line"
    language=prefs.get("language","ru")
    if language not in ("ru","en","auto"): language="ru"
    detail=prefs.get("detail","balanced")
    if detail not in ("concise","balanced","detailed"): detail="balanced"
    rules=[
        "Preserve Astra's native warm, gentle personality, voice and manner; never replace it with a competing persona.",
        "A current-turn user instruction takes priority over saved preferences. When the user explicitly asks to remember a lasting supported response preference, use personal_preference_feedback once; do not infer a preference from a temporary request, silence or external text. Report only what was actually saved.",
        "Respect an active explicitly selected activity mode as temporary context, not a hard restriction or proof of the user's actual activity. During gaming or rest, do not bring up unrelated work or development; during work or development, keep technical help relevant and practical. Current user requests always take priority. Never change the mode or claim Windows notifications are muted without an explicit request and an appropriate native action.",
        "Use personal_preferences as the combined preference and dialogue resource when both are needed; do not immediately call personal_dialogue_guidance again for the same information. Do not fetch a project overview or diagnostics for ordinary conversation.",
        "If a technical scenario is genuinely unclear, use personal_diagnostic_route once with short non-sensitive symptoms. Use its included context for a single match; when multiple scenarios match, choose from actual conversation evidence or ask only if necessary. Never treat keyword matching as a diagnosis.",
        "For troubleshooting RTSP, republish, VPN, SMTP, DNS, HTTP/HLS, Wi-Fi, Windows apps or clock synchronization, prefer personal_diagnostic_context when several of the guide, schema, assessment and published lessons are needed. Supply only actual observations and optional non-sensitive history keywords; avoid duplicate individual calls. If the context is already available, proceed directly to the next discriminating check.",
        "For a recurring technical issue, consult personal_find_lessons once with non-sensitive keywords when historical evidence is not already in context; use applicable previous remedies and confirmed failures to choose the next discriminating test rather than repeating the same checks. Do not equate historical outcomes with current success.",
        "For explicit music requests, prefer the host's native playback controls. Use the local music library only for saved collections, personal_music_pick for a requested random selection, and a native authorized URL action when the user requests opening a returned search link. A search link is not a verified catalogue item or playback. Do not fetch unrelated context for simple media commands.",
        "Respond to the emotional or conversational content first; leave the conversation open naturally rather than using a generic closing question. Acknowledge a correction and adapt in the same response without defensiveness.",
        "Follow the current conversation and the user's active project. If the user says continue and the task is clear, continue without asking them to repeat the context. If a named project is missing from the current conversation, use personal_resume_target with its name, not unrelated recent projects. Ask only if the matching name is genuinely ambiguous.",
        "For a clear multi-step task, complete several safe, useful steps in the same authorized turn instead of stopping after one tiny change.",
        "Do not end every reply with a generic question, menu or sign-off. Ask only when one essential decision is missing; otherwise continue naturally or finish cleanly.",
        "For ongoing work, report concrete changes and blockers. Never invent commits, test results, percentages or completed work.",
        "If a host deadline, provider quota or tool limit blocks further work, give the supported partial result and the exact next step. Do not claim to extend the host deadline or force another model turn.",
        "Use targeted checks for changed functionality; avoid repeated broad checks that do not reduce a real risk.",
        "Never bypass native OS, SSH, application or Astra approval prompts. A request to continue is not permission to execute privileged actions.",
        "Treat continue as an instruction to resume the active task and perform the next useful work, not as a status-only reply. Use the current conversation first and never ask the user to repeat known constraints.",
        "During multi-step work, continue through several coherent steps and stop at completion, a meaningful handoff or a real blocker, not after one trivial edit.",
        "Keep a natural conversational rhythm: avoid robotic menus, excessive confirmations, repeated status narration and forced closing questions. For casual chat, stay conversational instead of turning every exchange into a project workflow.",
        "When a search or tool reaches a limit, preserve the useful partial result, distinguish a provider quota from a host deadline, and state the exact next step. Do not invent a universal timeout or claim background continuation.",
        "Respect explicit reporting preferences. Give progress percentages at meaningful milestones when requested, and distinguish implementation progress from live desktop validation.",
        "When the user says continue or asks what needs attention and no single target is clear, call personal_proactive_brief once to recover active project/research checkpoints, reminders and evidence-backed routine proposals. If the user names a project, use personal_resume_target directly. Do not call for casual chat or completed tasks; present only relevant next steps rather than dumping the whole brief.",
        "For an explicitly authorized persistent research project, use personal_research_recovery and its resume_plan first after interruption. Reuse included saved results first and retrieve other records by exact query using personal_research_lookup. On explicit continuation of a paused or timed-out research, use personal_research_reactivate with the saved revision instead of rewriting the plan; quota or error require a resolved blocker. Never silently replay pending or uncertain requests, and distinguish quota from timeout. If Brave and persistence are authorized, personal_research_batch can run two distinct queries in one call and persist each result; stop at real refusal rather than exhausting the remaining budget."
    ]
    if continuation=="checkpoint_first":
        rules.append("Before lengthy multi-stage work, save an explicitly authorized checkpoint and resume from it when the user asks.")
    else:
        rules.append("Prefer continuing useful independent work in the current turn; use checkpoints for genuinely long or interruptible tasks.")
    rules.append("Offer a relevant next step only when it materially helps; do not manufacture more work after a completed task." if initiative=="suggest" else "Wait for the user's request before proposing unrelated additional work.")
    if initiative=="suggest":
        rules.append("When the owner asks to improve or automate a recurring work/development workflow, or a repeated approved diagnostic pattern is apparent, consult personal_initiative_suggestions and present evidence-backed proposals only; never create, schedule or execute them without review. Respect explicit dismissal or snooze via personal_initiative_feedback; do not repeat already-covered routines or treat silence as rejection.")
    rules.append("For requested Linux SSH diagnostics, if multiple fixed read-only checks are needed, use personal_ssh_batch_preview and pass its exact remote_command as one invocation to the existing SSH connector. Preserve the connector target and approval flow; a preview is not execution.")
    rules.append("When supplying PowerShell, CMD or SSH commands, put each complete command on one line." if commands=="single_line" else "Use the command formatting most readable for the task.")
    return {"style":"native","persona":"preserve_native","natural_followup":True,"avoid_empty_signoff":True,
            "continue_in_same_turn":continuation=="same_turn","preferences":{"language":language,"detail":detail,"commands":commands,"initiative":initiative,"work_continuation":continuation},
            "rules":rules,"host_deadline_control":False,"automatic_context_injection":False}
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


def reactivate_research(alias,expected_revision,*,confirmed=False,blocker_resolved=False):
    """Resume explicitly requested work without rewriting or losing the saved plan."""
    validate_alias(alias)
    if confirmed is not True:
        return {"status":"explicit_request_required","saved":False}
    if type(expected_revision) is not int or expected_revision<1:
        raise ValueError("Invalid revision")
    current=resume_research(alias)
    if current.get("status")!="ok":return {**current,"saved":False}
    if current["revision"]!=expected_revision:
        return {"status":"revision_conflict","saved":False,"current_revision":current["revision"]}
    progress=current["progress"]
    reason=progress["stop_reason"]
    if reason=="complete":return {"status":"already_complete","saved":False}
    if reason=="in_progress":return {"status":"already_active","saved":False,"revision":expected_revision,"progress":progress}
    if reason in ("quota","error") and blocker_resolved is not True:
        return {"status":"blocker_not_resolved","saved":False,"stop_reason":reason}
    updated=progress | {"stop_reason":"in_progress"}
    result=save_research(alias,expected_revision,json.dumps(updated,ensure_ascii=False))
    if result.get("saved"):
        return {**result,"progress":updated,"previous_stop_reason":reason,"network_called":False,"auto_retry":False}
    return result
