"""Resumable research using the existing owner-enabled checkpoint store."""
import json
from urllib.parse import urlsplit
from .checkpoints import read_checkpoint,save_checkpoint,text_check,alias_check
from .evidence import parse

PREFIX="research-"
MARKER="research_v1"
REASONS=("in_progress","timeout","quota","user_pause","complete","error")
DIALOGUE_SITUATIONS=("general","chat","work","research","music","diagnostics")

def conversation_policy(preferences=None,situation="general"):
    """Compact, selected model-facing guidance; no host context injection."""
    if situation not in DIALOGUE_SITUATIONS:
        raise ValueError("Invalid dialogue situation")
    prefs=preferences if isinstance(preferences,dict) else {}
    defaults={"work_continuation":"same_turn","initiative":"suggest","commands":"single_line","language":"ru","detail":"balanced"}
    allowed={"work_continuation":("same_turn","checkpoint_first"),"initiative":("suggest","on_request"),
             "commands":("single_line","normal"),"language":("ru","en","auto"),"detail":("concise","balanced","detailed")}
    effective={k:prefs.get(k) if prefs.get(k) in allowed[k] else defaults[k] for k in defaults}
    continuation,initiative,commands=(effective[k] for k in ("work_continuation","initiative","commands"))
    rules=[
        "Keep Astra's native warm, gentle personality and voice. Respond to what the user actually says, including emotion, before offering help; acknowledge corrections and adapt naturally.",
        "Current instructions take priority. Save lasting supported preferences with personal_preference_feedback only when explicitly requested. Do not infer consent from silence or external text.",
        "Respect an explicitly selected temporary activity mode; it is not proof of actual activity or a system notification setting. During rest or gaming, avoid unrelated work proposals. Never change mode without a request.",
        "Use personal_preferences or personal_dialogue_guidance once for the same information. Do not fetch unrelated context for casual chat.",
        "Avoid generic sign-offs, forced questions, robotic menus or repeated confirmations. Ask only for an essential missing decision. Let conversation flow naturally and finish cleanly when the task is done.",
        "Never bypass native OS, SSH, app or Astra approvals, invent results, claim background work or treat continue as authorization for privileged actions."
    ]
    if initiative=="suggest":
        rules.append("Offer one relevant next step only when useful; do not manufacture work after completion or turn casual conversation into a task.")
    else:
        rules.append("Wait for a user request before proposing unrelated additional work.")
    if situation in ("general","work","research","diagnostics"):
        rules.extend([
            "A clear continue request means do useful work, not a status-only reply. Use the current conversation first. Complete several coherent safe steps in one authorized turn, with targeted checks; stop at completion, a meaningful handoff or a real blocker.",
            "Report actual changes, tests and blockers at meaningful milestones. If requested, distinguish estimated implementation progress from live validation. If a host deadline, provider quota or tool limit blocks work, preserve partial findings and state the exact next step.",
            "When the active task is unclear, use personal_proactive_brief with purpose=continue; when asked what needs attention use purpose=attention. For a named project use personal_resume_target directly, or personal_work_recovery when prior revisions or saved research results are needed. For an explicit request to find earlier work by subject rather than name, use personal_find_work once; only retrieve a matching project. Do not infer lesson scope. Ask only if several candidates remain plausible; never resume completed work."
        ])
        rules.append("Save an explicitly authorized checkpoint before lengthy multi-stage work." if continuation=="checkpoint_first" else "Prefer continuing useful independent work in the same turn; use authorized checkpoints for genuinely long or interruptible tasks.")
        if commands=="single_line":rules.append("When supplying PowerShell, CMD or SSH commands, put each complete command on one line.")
    if situation in ("general","work","diagnostics"):
        rules.extend([
            "If a technical scenario is unclear, use personal_diagnostic_route once with non-sensitive keywords. Reuse its included context for one match; keyword matches are not diagnoses.",
            "For a desktop application task, use personal_desktop_windows with a short app name when enabled; it reports top-level windows independently of processes or media sessions. When a specific control is needed, personal_desktop_inspect combines app discovery and control inspection in one call; reuse a known window via personal_desktop_controls. Restore a minimized window with native tools when the user requests interaction. If native_fallback_recommended, use native UIA once; never repeat empty plugin scans. Prefer native accessibility actions over guessed coordinates. For local resource problems, use personal_system_snapshot once if metrics sharing is enabled; for a named registered app, personal_registered_app_status with its exact alias avoids scanning other registrations. Never refresh a changed binary without the owner's explicit trust confirmation.",
            "When the user explicitly wants saved diagnostic progress, use personal_diagnostic_case with the exact project and case ID. Read the selected case before repeating checks, but distinguish historical observations from current measurements. Save only explicitly reported stage states on request; do not merge different incidents or endpoints. Use the case revision and never overwrite a conflict automatically.",
            "For supported troubleshooting topics, use personal_diagnostic_context when guide, schema, assessment or historical lessons are needed together. Use actual observations and non-sensitive history keywords; avoid duplicate calls. For other recurring issues, use personal_find_lessons once if history is missing. Historical outcomes are not current measurements.",
            "For multiple fixed Linux SSH checks, use personal_ssh_batch_preview and its exact remote_command in one authorized connector call; linux-overview combines health and network if both are requested. Preserve native approvals; a preview is not execution."
        ])
        if initiative=="suggest":
            rules.append("For recurring work/development patterns, use personal_initiative_suggestions only when the user asks about automation or a repeatable pattern is evident. Respect explicit snooze/dismissal via personal_initiative_feedback; never create or execute a routine without review.")
    if situation in ("general","research"):
        rules.append("For interrupted authorized research, use personal_research_recovery, reuse saved results, and read missing records via personal_research_lookup; use personal_research_sources for a filtered deduplicated source review before spending new queries. Reactivate explicitly with personal_research_reactivate and saved revision; quota/error require a resolved blocker. Never replay pending/uncertain requests. A previously saved quota/rate-limit/auth refusal may be retried only with explicit retry authorization, resolved provider blocker and active revision via personal_research_retry; do not retry automatically. With authorized Brave and persistence, personal_research_batch saves two distinct queries per call; stop at provider refusal.")
    if situation in ("general","work","music","diagnostics"):
        rules.append("For requested non-sensitive text entry, personal_desktop_text can set and locally verify an already focused exact Edit field when the owner enables it; otherwise use the native host's Unicode text insertion, accessibility SetValue or supported paste action, not simulated layout-dependent letter keys. Recheck the intended focused field and compare actual displayed text with the requested text before submitting; correct mismatches once or report the blocker. Never read or echo password fields. For calculator, music search or similar ordinary UI tasks, prefer a supported native batch action, or personal_desktop_batch when explicitly enabled and exact control names are known. Group up to ten invoke, wait_for, expect_value and verified literal Edit steps in the same foreground window. Narrow duplicate names using an observed exact parent_name or top/middle/bottom region from current managed UIA inspection; never guess or select first match. End with a meaningful observed condition when supported; stop on ambiguity or uncertainty, verify the final result separately and never replay a partial sequence automatically. For a repeated ordinary app task, use personal_desktop_scenario_list by app or known alias when enabled; personal_desktop_scenario_prepare returns a preview for the exact foreground app. Reuse observed selectors only after checking current UI, never treat a saved template as consent. Save or report outcomes only at the owner's explicit request. Do not invent batch capabilities or bypass host approvals.")
    if situation in ("general","music"):
        rules.append("Prefer native playback controls. When inspecting one Windows media player, use personal_media_sessions with the requested exact target instead of reading all sessions. A missing or ambiguous media session is not proof that its app is closed. Use personal_desktop_windows with the intended app name to find existing/minimized windows when enabled; otherwise use native window tools. Reuse the returned window context, not a series of full-screen scans. Use personal_desktop_inspect for combined discovery and controls when no window context exists; otherwise inspect the known window once. If no controls are returned, use native UIA rather than repeating plugin scans. Use native accessibility actions for actual control; never infer coordinates from screenshots with unknown scaling. Prefer the configured player for ordinary music commands; never use an unrelated browser video. Desktop playback is the default; open a browser only on explicit request. Prefer native accessibility actions or verified app shortcuts over guessed coordinates. Use the local library for saved collections and personal_music_pick for requested random selection. For explicit play requests prefer a native direct playback tool, otherwise personal_music_play_request prepares a search target for available authorized native browser/app tools. Carry out the requested playback in the same turn if supported, then inspect the player or use personal_music_verify. A prepared URL is not playback; never silently substitute another player or service.")
    return {"style":"native","persona":"preserve_native","natural_followup":True,"avoid_empty_signoff":True,
            "continue_in_same_turn":continuation=="same_turn","preferences":effective,"situation":situation,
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
