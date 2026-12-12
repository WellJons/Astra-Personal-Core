# Local one-time and recurring reminders (0.36.0)

Personal Core can store one-time reminders in the local `core.sqlite3` database and deliver them through an owner-configured native Astra command.

## Owner setup

1. Enable **Local reminders** in Personal Core settings.
2. In Astra's command editor, create a saved command that listens to `on_reminder_due`.
3. Attach the native notification or speech action you want.
4. Keep the command limited to the reminder notification; it does not need shell or system access.

The feature is off by default. It reuses the existing `fire_trigger` permission ID and adds no new host permission. No reminder is delivered unless both the setting and a saved listener are enabled.

## Model tools

- `personal_reminder_add(scope, title, due_at)`: create one reminder only when the user explicitly asks. `due_at` must be ISO-8601 with an explicit offset, for example `2026-12-13T09:00:00+07:00`.
- `personal_reminder_list(scope)`: list pending, missed and uncertain reminders in that scope.
- `personal_reminder_cancel(scope, reminder_id)`: cancel one pending reminder by its exact returned ID.

Allowed scopes are personal, work, development and gaming. Titles are limited to 160 printable characters. A reminder must be at least 30 seconds and no more than 365 days in the future. The original offset is retained for display; scheduling uses UTC. Daily and weekly recurrence preserve that fixed offset; they do not infer an IANA timezone or adjust for daylight-saving-time changes. Recreate the series if the local UTC offset changes.

## Delivery behavior

- The monitor checks every 10 seconds, only while the owner-enabled setting and native listener are both active.
- Reminders more than 24 hours overdue become `missed`; they are not delivered late.
- Delivery is attempted once. If the host call fails or is interrupted, the state becomes `uncertain` and is never automatically retried, avoiding duplicate notifications.
- If Astra is unavailable before delivery begins, the reminder remains pending.
- If the monitor is cancelled while SQLite is claiming a due reminder, it waits for that local claim to finish and releases the claim before cancellation completes. This prevents a listener toggle from stranding a reminder until Astra restarts.
- No chat message is sent, no command is executed, no background model call is made.

This is a reminder/notification building block, not a general autonomous task runner. Exact parity with the disabled Auto Assistant plugin remains unverified.

## Recurring reminders

personal_reminder_repeat(scope,title,due_at,recurrence) accepts daily or weekly. A recurrence preserves the explicit offset supplied in the first occurrence, not a geographical time zone or daylight-saving changes. The same reminder ID identifies the entire series; cancel it with the existing cancel tool. A notification already in flight may still arrive, but no later occurrences will be scheduled. Each completed or uncertain delivery advances atomically to the next future occurrence; the prior occurrence is never retried. Series more than 24 hours overdue skip directly to the next future occurrence, rather than generating a backlog. The list includes next due time, last outcome, last due time and skipped count. Older databases migrate additively. The original trigger fields and permission are unchanged. No general task execution, monthly schedules or live desktop acceptance is claimed.

## Native voice (0.37.0)

Enable Local reminders and Speak reminders in Astra voice for direct native speech without creating an editor command. If a saved listener exists it takes precedence. The returned delivery_route describes the active configured path, not proof of actual notification delivery. Direct speech uses the saved title only, not a model turn; failed or interrupted delivery is uncertain and not replayed. The existing speak permission is reused; review the setting explicitly.
