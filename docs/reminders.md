# Local one-time reminders (0.31.0)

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

Allowed scopes are personal, work, development and gaming. Titles are limited to 160 printable characters. A reminder must be at least 30 seconds and no more than 365 days in the future. The original offset is retained for display; scheduling uses UTC.

## Delivery behavior

- The monitor checks every 10 seconds, only while the owner-enabled setting and native listener are both active.
- Reminders more than 24 hours overdue become `missed`; they are not delivered late.
- Delivery is attempted once. If the host call fails or is interrupted, the state becomes `uncertain` and is never automatically retried, avoiding duplicate notifications.
- If Astra is unavailable before delivery begins, the reminder remains pending.
- If the monitor is cancelled while SQLite is claiming a due reminder, it waits for that local claim to finish and releases the claim before cancellation completes. This prevents a listener toggle from stranding a reminder until Astra restarts.
- No chat message is sent, no command is executed, no recurrence is created, and no background model call is made.

This is a reminder/notification building block, not a general autonomous task runner. Recurring schedules and exact parity with the disabled Auto Assistant plugin remain outside this increment.
