# Astra First — capability reuse policy

Sources checked: https://knice.tech/ ; https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/1-orientation/what-is-a-plugin.md ; https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/4-sdk/python.md ; https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/3-reference/config-fields.md .

Separate advertised product features, documented SDK hooks, and locally verified behavior. The installed version and enabled modules still need live confirmation.

| Feature | Decision |
|---|---|
| Voice, wakeword, screen, chat/task/code modes, gaming | Use Astra. Do not write another model or voice stack. |
| Application launch, general search, files | Prefer built-in tools; existing Personal Core implementation is optional operator-controlled fallback. |
| Memory/persona | Keep built-in conversational memory/persona; supplement with scoped technical records, reviewed lessons and explicit reference handoffs. No competing chat memory injection. |
| Commands, conditions, triggers, scheduling | Use native command editor; expose domain-specific actions and do not build a parallel scheduler until a documented gap is proven. |
| Plugin settings | Use manifest JSON schema and OnConfigChanged for non-secret preferences; standalone dashboard remains optional for local data management. |
| UI | Prefer official UI contributions/Kit for future integration; do not request dom_access for ordinary settings. |
| Git, Mac storage, specialized diagnostics | Extend only gaps; verify actual installed features first. |
| SSH approvals | Respect native confirmation; no SDK permission to disable per-command confirmation identified. |

0.9.0 exposes two non-AI actions in Astra's command editor: diagnostic_preview_action (preview only), local_health_action (same explicit local diagnostics opt-in as chat). No shell or SSH actions. Users configure their own triggers/conditions via native editor; no scheduled tasks are installed. Action output may be forwarded by the user's native workflow, so metrics opt-in remains required. Native settings are optional: enable native_profile in the plugin settings to prefer those values. Otherwise the existing local profile is used. It affects our preference tool, not Astra's own system prompt. Local diagnostics sharing remains separately controlled by the local profile; native configuration cannot enable it.

SDK documentation describes request_settings_change and propose_command, but upstream docs warn that daemon support may be missing in released versions. Do not rely on them until live checks. A saved proposed command is not full-trust automation. No change to native approval settings. No new host RPC permissions.

Next: validate manifest and bundle using official CLI; test actual registration and command editor; compare installed features and remove redundant defaults only after verification. Do not add a competing automation service or app launcher by default.
