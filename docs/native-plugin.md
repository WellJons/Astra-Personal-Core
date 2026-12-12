# Native Personal Core plugin (0.16.0)

Official Python SDK 0.6.5, `Plugin` and `@tool`, manifest capabilities `tools` and `actions`. Reference: https://pypi.org/project/astra-plugin-sdk/0.6.5/ and https://github.com/mihailinl/AstraPlugins/tree/master/examples/text-utils (upstream branch may change).

This plugin does NOT call another model or the Edward bridge. Astra invokes tools during its normal subscription-backed conversation. It does not declare host permissions, background triggers or a client capability. The operating system still trusts its process; no SDK sandbox is assumed.

Local configuration, outside the repository:

```powershell
py -3.12 -m personal_core.profile set language ru
py -3.12 -m personal_core.profile set detail balanced
py -3.12 -m personal_core.profile set commands single_line
py -3.12 -m personal_core.profile set initiative suggest
py -3.12 -m personal_core.profile set work_continuation same_turn
py -3.12 -m personal_core.profile set diagnostics on
```

The last setting explicitly allows basic OS/disk metrics to be returned to Astra and potentially processed in the cloud. Default off. No hostname, username, file names, raw memory or credentials in tool results. Reset or edit settings locally. The model cannot change them through this plugin.

Read-only local sysadmin:
```powershell
py -3.12 -m personal_core.sysadmin snapshot
py -3.12 -m personal_core.sysadmin tcp 127.0.0.1 8765
```

TCP tests only one explicit numeric address and port; not a model tool. Do not equate TCP success with service health.

Testing:
```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m unittest discover -s tests_sdk -v
```

Version 0.9.0 was installed and three tools were invoked in a real desktop chat by the operator. New versions still require live validation. Do not enable client/send_chat_message permissions. SDK imports and method tests are not proof of actual host integration. No automatic context injection: preferences are available only when Astra calls the tool. A later phase may add host-supported context features if verified.

Two additional native tools expose the fixed diagnostic catalog and plan previews only. They never execute a command or approve a task. Local plan execution and SSH remain operator CLI features. See [plans and context](plans-context.md) and [SSH](ssh-runbooks.md).

The sixth native tool, personal_skill_preview, proposes a declarative composition of two allowed read-only diagnostic functions. It does not create database rows, approve or execute anything. See [Skill Factory](skills-initiative.md).

Local dashboard and inventory are operator-only; see [dashboard](dashboard.md) and [installation](install.md). No extra host permissions or native tools added in this release.

The seventh native tool retrieves exactly one operator-approved text handoff by random ID. No directory enumeration or raw memory access. See [handoffs](workspaces-handoff.md).

The eighth native tool, personal_request_app, creates a pending launch request for an already registered alias only. The operator approves in the local UI. No executable paths or arguments accepted from the model. See [apps and projects](apps-projects.md).

In 0.9.0, use the built-in Astra plugin settings for preferences by enabling native_profile. The local profile remains a fallback; the diagnostics opt-in is still local and cannot be changed by this native profile. The native command editor exposes diagnostic_preview_action and local_health_action. See [Astra First](astra-first.md). Prefer the built-in app launcher before requesting the optional Personal Core app launch fallback.

0.10.0 ignores legacy tone in both native and local preferences. Native character and voice are unchanged. The preference tool reports its source. personal_workflow_guide returns generic diagnostic checklists only, not server execution. Russian and English setting labels are provided; actual rendering depends on installed Astra.

0.11.0 exposes personal_evidence_schema and personal_assess_evidence. These tools assess only provided observations; they do not execute commands or measure anything independently. See [evidence](evidence.md).

0.12.0 exposes personal_save_lesson_draft and personal_find_lessons; only the operator can verify and publish exact non-sensitive content. Any chat with the plugin may read published work/development lessons. No automatic memory export, no personal/gaming access. See [knowledge](knowledge.md).

0.13.0 adds music search links and three manual/native-editor actions. No DOM access, polling, auto chat messages or service credentials. See [companion](companion.md).

0.14.0 adds three checkpoint tools, owner-controlled project access, and a return-status native action. No host RPC permissions or DOM access. The action does not schedule itself or speak; configure native commands explicitly. See [checkpoints](checkpoints.md).

0.15.0 provides research plans and resumable checkpoints through a dedicated enabled project alias. It does not change model deadlines, provider quotas or chat lifecycle. See [research](research.md).

0.16.0 requests only fire_trigger to enable the owner-configured on_user_return event. No DOM, client or send_chat_message permissions. Disabled by default. See [return monitor](return-monitor.md).

0.26.0 adds work_continuation to the local profile and native settings. Defaults are Russian, one-line console commands, helpful initiative and same-turn completion. personal_dialogue_guidance returns native-persona-preserving model guidance. These are tool-mediated preferences, not system-prompt injection; Astra must invoke the tools. The plugin cannot change the host deadline or force another turn. Project continuation now returns saved summaries, blockers, and research findings, with a configurable 14/30/90/180-day lookback (90 default).