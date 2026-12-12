# Natural dialogue and continuation (0.26.0)

Personal Core deliberately does not install a second model, replace Astra's persona, or modify its subscription-backed inference. It exposes two model-facing resources:

- personal_preferences: current response preferences plus the dialogue policy.
- personal_dialogue_guidance: the detailed continuation policy for open-ended conversation and ongoing work.

Defaults are Russian, balanced detail, one-line PowerShell/CMD/SSH commands, helpful but relevant initiative, and continuation of several safe independent steps in the same authorized response. The policy asks Astra to avoid generic sign-offs and forced questions, not stop after a trivial micro-change, keep its native warm personality, and be honest about tests, progress and blockers.

work_continuation can be same_turn or checkpoint_first. The latter asks the model to save an explicitly authorized checkpoint before lengthy multi-stage work. The setting does not change model deadlines.

On continue, Astra should use the current conversation first. If the active task is unclear, it may inspect the owner-enabled checkpoint list. One clearly matching project can be resumed read-only; multiple equally plausible projects require one concise clarification. Checkpoints include summary, blockers and next step; research checkpoints additionally include goal, findings and consulted sources. The lookback window can be 14, 30, 90 or 180 days.

## Hard limitations

- Astra must actually call these tools for the preferences to influence a response.
- The plugin cannot inject hidden chat history or change Astra's system prompt.
- It cannot extend a host/model timeout, prevent an upstream quota limit, or force another model turn.
- It cannot bypass OS, SSH, app or Astra confirmation prompts.
- A saved checkpoint is historical user-provided context, not verified current state.

If a task hits a limit, the correct behavior is to provide the useful partial result, state the actual blocker, and give the precise next step. Do not pretend the task continued in the background.

## 0.38.0 proactive continuation

The new `personal_proactive_brief` tool aggregates only local saved state: up to three active project/research candidates, a small prioritized reminder list, and evidence-backed routine proposals. It reports whether reminder delivery is currently configured. It does not browse, resume a project, execute a skill, create a reminder or send a notification.

Model guidance calls this brief once when the user asks to continue or asks what needs attention and no single target is clear. If the user names a project, resolve that project directly. Do not call the brief for casual conversation or a completed task, and present only the relevant next step rather than dumping every result.

## 0.31.0 conversation rhythm

The model-facing guidance now makes several expectations explicit: a short “continue” resumes the active task and should lead to actual work, not a status-only answer; several coherent safe steps should be completed before stopping; casual conversation should remain casual rather than becoming a checklist; and progress reports should appear at meaningful milestones instead of repeating after every micro-change. When a search limit is reached, preserve findings already obtained, distinguish a provider quota from the host deadline, and explain the next concrete step. These remain model-facing instructions: the plugin cannot force Astra to call a tool or extend a host deadline.

## 0.40.0 explicit preference adaptation

When the user explicitly requests a lasting change, `personal_preference_feedback` stores a supported enum locally in `adaptation.sqlite3`. It never stores the utterance, credentials, sensitive traits, or inferred opinions. The five supported preference keys and allowed values are the same as the practical response settings. A current-turn instruction overrides saved values for that turn. A saved override takes precedence over the local or native base setting until the user resets it. Say that a specific preference should return to default to reset it, or request reset of all learned response preferences. `personal_preferences` exposes the explicit overrides and read status; the separate dialogue tool uses the same effective values. Astra still has to call the tools; no changes to native voice, model, approval flow or subscription.

The proactive brief uses the configured 14/30/90/180 day horizon, and the dialogue guidance discourages redundant preference and dialogue calls for the same response.


## 0.49.0 focused guidance
Both preference and dialogue tools accept situation=general (default), chat, work, research, music or diagnostics. Common persona, preference, activity and authorization guidance remains; specialized rules are returned only for relevant situations. This reduces redundant guidance, not the host's deadline. personal_proactive_brief accepts purpose=overview (default), continue (no reminder/routine lookups), or attention (prioritizes actionable reminders and appropriate routines). A unique continuation candidate may be suggested; multiple candidates remain undecided. No new permissions or automatic action. Host selection and conversational quality require live acceptance.
