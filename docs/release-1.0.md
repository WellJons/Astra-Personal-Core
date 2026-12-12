# Personal Core 1.0.0 — installation baseline

The first full feature baseline is frozen for desktop acceptance. The version number is not a claim of completed live testing.

- Native Astra model, voice and persona remain unchanged. No separate local LLM, server, or Mac mini required for this plugin.
- Existing native computer, browser, SSH and music controls remain the first choice. No bypass of host permissions or automatic chat injection.
- Personal Core adds scoped preferences, temporary activity, project and research recovery, saved diagnostic observations, owner-published technical experience, optional aggregate Windows metrics, registered application support, local music collection and GSMTC transport fallback, optional reminders/return speech and verified GitHub update staging.
- Specific song playback is a handoff to available native host controls. The plugin checks reported media metadata; service identity and audible sound are not proven by a Windows media snapshot.
- Host deadlines, native permission policy, and plugin import are controlled by Astra. Brave search is optional and needs the user's configured API access.
- Backup is local, operator-run and verified; it is not automatic restore and excludes Astra host settings. Retain the prior verified release.

## Installation gate
1. All three GitHub workflows for the 1.0.0 commit must be successful and the matching local-v1.0.0 release must exist. Package workflow runs the core and SDK tests and official CLI conformance/verification.
2. Follow the [installation guide](install.md). Keep a verified backup and previous bundle before any update. Use the supported local import UI.
3. Check personal_core_status reports 1.0.0. Test actual host registration, dialogue, native approvals, music, diagnostics, project recovery, updates and reminders using the [20 acceptance scenarios](desktop-acceptance.md).
4. Report pass/fail/blocked/not run from observed desktop evidence. Fix only concrete failures before adding features.

No marketplace publication, silent update installation, or global permission bypass. The release is ready for installation only after the CI gate, and for routine production use only after relevant live acceptance.
