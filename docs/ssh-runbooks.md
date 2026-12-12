# SSH: fewer prompts without bypassing Astra controls

SDK host permissions are not the same as confirmation of built-in assistant tools. No documented SDK API was identified for disabling native per-command SSH approval. Do not patch host settings, simulate confirmation clicks or route a denied operation around the host's approval layer. For diagnosis of repeated prompts, collect Astra version, tool name, exact confirmation text and whether Full Access persists in the current session; do not include credentials. See upstream https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/ru/3-reference/permissions.md .

Independent operator CLI: two reviewed, fixed, read-only Linux runbooks. Preview then invoke a whole runbook in one explicit command. This is not a replacement for the native SSH tool or an AI-callable SSH executor. Use only hosts you administer and are authorized to access, with trusted SSH config aliases and previously verified host keys. No password collection, OTP bypass, arbitrary commands, sudo, changes, or automatic retry. Output stays in the operator terminal and may contain sensitive network metadata. Existing SSH authentication and organizational policies still apply.

```powershell
py -3.12 -m personal_core.runbooks linux-health
py -3.12 -m personal_core.runbooks linux-health --host my-server --execute
py -3.12 -m personal_core.runbooks linux-network --host my-server --execute
```

The example alias is a placeholder, not a configured host. BatchMode intentionally fails if interactive auth is required. Corporate jump/OTP workflows are not integrated. A timeout does not prove remote cancellation. Partial results are possible. Real SSH has not been tested; tests mock the process. Future native workflow support must use documented host permissions and user approvals.
