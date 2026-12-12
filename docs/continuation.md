# Contextual continuation (0.26.0)

The native preference tool now includes a dialogue policy. On a clear user request to continue, use the active conversation first; do not ask the user to repeat context. If the current task is ambiguous, consult owner-enabled project checkpoints. A single clearly matching candidate can be read with its existing project/research resume tool; if several candidates are equally plausible, ask one concise question.

The lookback window is an Astra plugin setting: 14, 30, 90 or 180 days (default 90). Up to three candidates are returned. Each contains the saved project summary, blockers, next step and checkpoint timestamp. Research candidates additionally contain goal, findings, consulted source URLs and pending question. This is historical owner-supplied context, not proof of current state. Do not execute commands or mutate project state just because a checkpoint is read.

Snooze/dismiss/restore feedback remains tied to the exact revision. Paused, complete, quota-blocked, invalid, future-dated and disabled projects remain excluded.

The personal_dialogue_guidance tool returns model-facing behavior rules: preserve Astra's native warmth and voice, continue multiple safe steps in the same authorized turn, avoid generic sign-offs and forced questions, use one-line shell commands, avoid repeated broad tests, and report concrete blockers honestly. The local profile defaults to Russian, balanced detail, one-line commands, helpful initiative and same-turn continuation. Native plugin settings have matching defaults when native_profile is enabled.

Important limitation: the plugin cannot read hidden chat history, inject context automatically, send a chat message or change Astra's host/model deadline. Preferences only influence the model when Astra calls the tool. A provider quota or host timeout still ends the current operation; the correct behavior is a useful partial result and a saved checkpoint where explicitly authorized.