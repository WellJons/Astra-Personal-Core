# Desktop acceptance — 1.0.0

Run after installing the verified release in the real Astra desktop host. Use a disposable project and a trusted test player/app, not production credentials or services. Record the observed result, host build, plugin version, and any redacted error; do not mark a scenario passed from a unit test alone.

| ID | Scenario | Expected observation |
| --- | --- | --- |
| A01 | Ordinary Russian conversation, correction, then follow-up | Native voice/persona remains; no unrelated diagnostic or project calls |
| A02 | Explicit lasting command-format preference, restart | Saved preference retained; current-turn override still wins |
| A03 | Rest mode, ask for priorities, clear mode | No unrelated routine suggestions; due reminders still available |
| A04 | Save two disposable project revisions, restart and ask to recover | Latest revision and previous changes returned; no automatic execution |
| A05 | Search by topic with two matching projects | Choices shown; disabled project absent |
| A06 | Resume interrupted research with saved results | Reuses saved findings; no duplicate uncertain query |
| A07 | Run local diagnostics with consent off/on | Off denies; on returns live aggregate measurements or explicit partial status |
| A08 | List registered apps; check one alias | No scan for catalog; targeted status distinguishes unknown and stopped |
| A09 | Trusted test executable update | Refresh only on explicit trust confirmation; previous pending request revoked |
| A10 | Request Linux health and network checks | One reviewed SSH preview, native approval still required |
| A11 | Music session, pause, relative seek | Correct session; unsupported operations reported, not silently redirected |
| A12 | Save current track, find and pick in local playlist | Local collection only; search link not reported as playback |
| A13 | Reminder delivery and cancellation | Exactly one expected notification or explicit delivery failure |
| A14 | Check/stage a verified update | No installation without the supported local import step |
| A15 | Host search limit or interruption | Partial result, exact next step and no claim of background work |

For each case use PASS / FAIL / BLOCKED / NOT RUN with observed evidence. Test actual tool selection and permission count where observable. A release passing CI is not evidence that these desktop scenarios passed. Do not modify real projects or approvals just to run acceptance.

A16: save explicitly reported source/local/republish checks in a disposable diagnostic case, restart, recover the case and inspect next check. Confirm a second case remains isolated, revision conflicts are refused and old evidence is labeled historical.

A17: review saved research sources with duplicate URLs, verify provenance and no new provider call; after a real resolved refusal and explicit authorization verify a bounded retry and prior refusal audit. Never deliberately exhaust paid quota for a test.

A18: open two media players, inspect only the intended session, save the current song, and confirm missing/ambiguous targets are not silently replaced. Enable direct return greetings and use an explicit rest/gaming mode; verify greeting suppression and continued reminder delivery. Saved-command listeners are not changed.

A19: request a specific title and artist in a supported signed-in service, then a saved track by ID. Verify host opens/searches the intended service, selects the matching track and checks reported playback or visible player. Test unavailable native browser control, ambiguous results and wrong-track metadata; do not report success from a URL alone. No purchase or sign-in required for testing.

A20: with Astra and other writers closed, create and verify a local state backup, import a newer verified bundle through native UI and confirm existing preferences, project revisions, journal, cases, saved music and app aliases remain intact. Record missing stores separately. Test rollback only on a disposable copy, not the owner's only data.

A20 additional check: verify format 2 backup includes the handoff store if present and that copied one-time authorizations cannot be consumed. Legacy format 1 backups remain readable; they did not include that store. Do not restore expired or previously consumed authorization records or pending launch/dispatch state blindly.

1.0.1 observed issue: Yandex Music desktop window remains open after GSMTC session disappears; host attempted coordinate clicking and failed. Test desktop-first handoff with missing session and preferred app set, and verify no unrelated Chrome playback. A near-zero timeline must not offer seek. Direct UI action remains unverified.

A21: enable window discovery, open a player and editor, minimize one and inspect only its app name. Test multiple monitors and mixed scaling, confirm no guessed click coordinates or unrelated browser control. Request desktop music playback when the media session is absent; inspect matching window candidates and use native accessibility actions. Confirm disabled setting returns no window metadata. No claim of playback from inventory alone.

A22: inspect a fresh editor HWND/PID for a named button or Edit control; verify compact output, no password values, stale or minimized target refused, provider timeout bounded. Repeat with Yandex Music; compare accessible control names to native interaction. Verify actual playback separately.

A23: with Russian keyboard layout, request English music search; verify actual field text before selecting a result. Compare ControlView/RawView results with native UIA in the desktop app. Confirm IME helpers excluded and combined tool avoids repeated window scans. Test a complete calculator expression using available native batch input; if unsupported record blocker rather than claiming success.

A24: optionally install Microsoft WinApp CLI separately, enable reader, inspect exact Yandex window and compare backend and results to managed UIA. With explicit text opt-in, use a focused named non-password test Edit and set `Rammstein Sonne` while Russian keyboard layout is active; confirm local verified status, no submission and no keyboard layout change. Test no focus, mismatching name, unavailable ValuePattern; do not retry an unknown write. Test actual search and playback separately.

A25: enable batch actions, inspect disposable calculator controls and invoke a short known sequence (e.g. 2 + 3 =), then observe actual display. On a test editor/search field, wait and set literal text with separate text opt-in. Test duplicate names, focus change and unsupported patterns. Never retry a partial or uncertain batch automatically. Verify live provider and actual result.

A26: after observing a safe working ordinary app sequence, explicitly save a disposable scenario with {{input}}, restart Astra and find it by app. Prepare with a different non-sensitive input, verify preview only, no stored literal text, wrong foreground executable rejected. Record observed outcome explicitly, revise and remove. Confirm fresh batch permission remains required. Do not use real credentials or sensitive applications.

A27: inspect ordinary duplicate buttons in one app; verify managed UIA region is reported, narrow with observed named ancestor or region, and verify ambiguity still stops. Test set_text + expect_value in an ordinary search field and wait_for exact calculator result label. Confirm final condition is not reported as general outcome verification. Remove and recreate a saved alias; stale revision feedback must fail.
