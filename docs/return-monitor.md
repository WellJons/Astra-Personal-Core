# Native return event and search timeout diagnostics (0.16.0)

The plugin requests fire_trigger, documented in https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/3-reference/permissions.md . The user must approve the update's manifest and explicitly enable the return event in settings. Create a saved command listening to Personal Core's on_user_return trigger, with a chosen native notification or speech action if available. No automation is created automatically. The plugin cannot send chat messages as the user, and requests no DOM/client/speak permission. Native command safety checks remain intact.

The Windows session idle duration is sampled every 10 seconds only when enabled and a listener exists. A transition after the selected idle threshold fires at most once per 10-minute cooldown within one continuous monitoring configuration. Reset/restart discards history; first sample never triggers. No window inspection, key capture or input content. The host can reject delivery; no retry on uncertain delivery. Disable the setting or remove the listener to stop sampling. A saved command must be reviewed by its owner; do not attach unattended privileged actions. The event is not proof of identity or presence. No automatic chat reopening, no deadline bypass.

Timeout analysis runs locally against an explicitly chosen UTF-8 log (last 2 MiB). Example from the repository root in an authorized PowerShell/SSH session:
```powershell
py -3.12 -m personal_core.timeout_report "C:\path\to\selected.log"
```
Only counts and categories are returned, never raw lines or the path. Do not send complete logs or secrets. Counts can match configuration text or unrelated errors. Check the precise event time and native search settings before attributing the cause. The actual Astra log location is not assumed. No automatic discovery or reading Astra settings files. The actual host search deadline is not changed.

Live Windows event routing and real Astra timeout logs still need verification. Automated tests use synthetic samples and mocked SDK calls.
