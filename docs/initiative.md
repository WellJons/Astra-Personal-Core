# Evidence-backed initiative suggestions

The initiative engine reads only the local `tasks` audit table. In 0.29.0, approved skill runs add one record per executed diagnostic step with tool ID, outcome and opaque skill/run IDs; raw command or diagnostic output is not copied into task history.

A suggestion requires a supported scope, at least three successful runs by default, and use on at least two distinct calendar days within the last 14 days. Only enumerated read-only tool IDs are eligible. Failed runs never count toward a routine proposal. Results include per-tool counts, active days, the latest successful observation and a compact evidence summary so the model can explain why a routine is being suggested. The tool returns a proposal only: no skill is created, approved, executed, or scheduled. A future skill still requires the existing owner review and explicit run confirmation.

The model-facing tool should be called when the owner asks for workflow improvements/automation or a genuine repeated pattern is apparent, not on every turn. It does not read chat transcripts, arbitrary files, personal memory or diagnostic output. Empty history produces no suggestion.