# Native voice companion (0.22.0)

Enable both the return event and Speak a greeting on return in Personal Core settings, and approve the new speak permission through Astra's import consent. It is off by default. Windows idle detection is shared with the existing ReturnMonitor. If a saved return command listens, it takes precedence over direct speech; no double greeting. Otherwise the plugin can use the native Speak RPC with short fixed Russian/English greetings. It does not start a conversation or read chat history. The daemon owns voice, account, lock and speech limits. Stopped, refused or failed speech is not retried. Disabling the setting stops the plugin's own pending speech when possible; it never stops other Astra replies.

The official permission docs describe Speak and client restrictions: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/3-reference/permissions.md . Conversation events require the client capability, refused to local imports; automatic capture of all chats is not implemented. ProposeCommand is also documented as not implemented in released hosts at the time of inspection. No client, DOM, or send_chat_message permissions. Existing downloader rejects the expanded permission set, so this version needs a normal manual import and review; no bypass. Tests use mock speech responses; actual host availability and voice behavior remain unverified.

## 0.37.0

The optional reminder_voice setting permits direct native speech when reminders_enabled is also on, even without a saved command. A saved listener always takes precedence for that event. Greetings and direct reminders share one plugin-local speech slot; busy reminders remain pending without starting speech. A refused, stopped or uncertain speech attempt is not replayed. Disabling an unrelated route does not interrupt the active route. The direct greeting uses four short warm phrases rather than closing every greeting with a question. No arbitrary speech tool, model turn, or new permission ID. Host speech permission and limits still apply. Actual installed voice behavior requires desktop acceptance.


## 0.54.0
Direct return greetings honor an explicitly active rest or gaming mode and skip that greeting rather than delaying or replaying it. Expired modes do not suppress greetings. Saved-command listeners retain precedence and are unchanged, as are reminders and normal host conversation. No new permission or system notification changes.
