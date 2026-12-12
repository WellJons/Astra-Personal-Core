# One-call SSH diagnostics

`personal_ssh_batch_preview` returns a fixed POSIX remote command for `linux-health` or `linux-network`. It reuses the same immutable commands as the operator CLI runbooks and wraps all steps in one shell invocation with per-step exit markers. It does not choose a host, open a connection, execute locally or bypass the native SSH connector approvals.

To reduce repeated prompts, Astra may pass the exact `remote_command` string to the already-connected native SSH tool as one request. The user still selects the target and approves the invocation. Whether the host presents one prompt or additional prompts is controlled by Astra/connector policy and must be verified in the desktop app. Do not split the batch back into individual calls unless the user asks.

Supported checks are read-only: `linux-health` (uptime, root disk, memory, kernel) and `linux-network` (interfaces, default route, socket summary). Commands are constants and no model-provided shell fragments are accepted.