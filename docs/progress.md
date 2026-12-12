# Readiness rubric

Equal-weight engineering estimates (12 categories), rounded arithmetic mean. This is a scope and validation estimate, not a count of lines or a measured probability. Full readiness requires actual user-desktop acceptance, not only passing CI. Keep the same categories in future reports.

| Area | 0.19.0 baseline | 0.20.0 | 0.21.0 | 0.22.0 | 0.24.0 | 0.25.0 | 0.26.0 | 0.27.0 | 0.28.0 | 0.29.0 | 0.30.0 | 0.31.0 | 0.31.1 | 0.32.0 | 0.33.0 | 0.34.0 | 0.34.1 | 0.35.0 | 0.36.0 | 0.37.0 | 0.38.0 candidate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Native Astra integration | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 |
| Native character/voice preserved by design | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Personalization | 80 | 80 | 80 | 80 | 80 | 85 | 90 | 90 | 90 | 92 | 92 | 92 | 92 | 92 | 92 | 92 | 92 | 94 | 94 | 94 | 94 |
| Technical diagnostics | 85 | 85 | 85 | 85 | 85 | 85 | 85 | 85 | 85 | 85 | 88 | 88 | 88 | 88 | 88 | 88 | 88 | 88 | 88 | 88 | 88 |
| Technical knowledge | 65 | 65 | 65 | 65 | 65 | 65 | 65 | 65 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 80 |
| Project memory | 75 | 80 | 80 | 80 | 85 | 85 | 90 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 | 95 |
| Music Controller replacement | 45 | 45 | 45 | 45 | 45 | 65 | 65 | 65 | 65 | 65 | 65 | 65 | 65 | 72 | 82 | 82 | 82 | 82 | 82 | 82 | 82 |
| Auto Assistant replacement | 50 | 60 | 60 | 70 | 70 | 70 | 70 | 70 | 70 | 75 | 78 | 84 | 84 | 84 | 84 | 84 | 84 | 88 | 94 | 96 | 97 |
| Long research | 40 | 45 | 60 | 60 | 75 | 75 | 75 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 80 | 88 | 88 | 88 | 88 | 88 | 88 |
| Natural dialogue continuation | 35 | 40 | 40 | 40 | 40 | 40 | 45 | 45 | 45 | 45 | 48 | 55 | 55 | 55 | 55 | 57 | 57 | 62 | 62 | 63 | 66 |
| Updates | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 | 75 |
| Desktop integration validation | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| Overall (rounded) | 64 | 66 | 67 | 68 | 70 | 72 | 73 | 74 | 75 | 76 | 76 | 77 | 77 | 78 | 79 | 80 | 80 | 81 | 81 | 81 | 82 |

0.20.0 adds eligible unfinished-work ranking, exclusion of paused/quota-blocked research, persistent revision-specific feedback and a native editor action. It cannot change model deadlines or force a new conversation turn. Actual speech/editor routing is still unverified; music service APIs and live desktop tests are outstanding. 100 for persona refers only to the absence of an override, not a measured model personality test.

0.21.0 implements the native web_search hook with a real, optional Brave Search API adapter; live API key, host provider selection and the original model timeout remain unverified. No other category increases.

0.22.0 adds opt-in direct native greeting speech, with saved command precedence. No measured improvement in conversation lifecycle or desktop testing.

0.23.0 adds explicit durable research query records and a local dashboard journal; no automatic capture of native searches or change to host deadlines. Live integration remains outstanding.

0.24.0 also shares the provider cooldown between search routes and avoids consuming a journal slot during a known cooldown. The 0.23.0 initial journal candidate has the same scope estimate; no additional readiness points for this fix.

0.25.0 adds owner-configured preferred media target, stop/toggle, native editor playback action, and explicit local music collection with playlists and search links. External streaming catalogue, account playlists, and desktop acceptance remain outstanding.

0.26.0 candidate: Russian/one-line-command/suggest/same-turn defaults; explicit model-facing dialogue policy; project checkpoint horizon 14–180 days and richer saved context. This is tool-mediated guidance only: Astra must call the tool, and no host deadline or automatic context injection is changed. Desktop acceptance remains 20%.

0.27.0: owner opt-in per-project milestone autosave (model tool only), project name search, coherent read-only research recovery packet. No new host permissions or desktop acceptance.

0.28.0: explicit lesson outcome feedback, persistent revision-bound statistics and relevance-first ranking; no model training or independent validation. Desktop acceptance unchanged.

0.29.0: approved diagnostic skill runs populate minimal local audit metadata; model-facing initiative suggestions now use actual repeated successful runs. No automatic execution or scheduling; desktop acceptance unchanged.

0.30.0: fixed read-only SSH runbooks can be sent to the existing native connector as one command invocation; model guidance covers evidence-backed initiative suggestions and SSH batching. Connector prompt behavior still requires desktop acceptance. The historical 0.29.0 and 0.30.0 overall values are corrected to the stated nearest-integer arithmetic mean.

0.31.0: persistent one-time reminders with local storage and owner-configured native trigger delivery; no new host permission IDs, chat messaging, recurrence or command execution. Dialogue guidance prioritizes actual continuation, natural casual conversation and honest handling of search limits. Initiative suggestions expose their evidence window and latest successful run. CI and official bundle conformance pass; live trigger delivery and installed-desktop acceptance remain unverified; overall estimate 77%.

0.31.1: cancellation during the asynchronous SQLite claim is handled without leaving a reminder stranded in dispatching state. A regression test covers cancel-while-claiming, release and subsequent single delivery. No new capability or permission; readiness score unchanged. The 0.31.1 bundle manifest remained at 0.31.0; this is corrected below and is now guarded by bundle verification.

0.32.0 candidate: the official music_provider capability now publishes Windows system media sessions into Astra's native music hub and routes play/pause/next/previous to the exact reported app session. It is gated by the existing Media fallback opt-in, uses no account credentials and adds no permission. Search, catalogue playback and live desktop acceptance remain out of scope. Bundle checks now enforce manifest/module version equality. Overall estimate 78%.

0.32.0 preflight follow-up: synchronized the installation readiness capability allowlist with the native provider and added version equality checks before staging, plus negative tests for stale versions and capabilities. No readiness points awarded for correcting checks.

0.33.0 candidate: native media provider and fallback expose seek, shuffle and repeat if supported by Windows, with relative timeline conversion and stale snapshot protection. Music Controller replacement estimated at 82% (account integration and installed-desktop acceptance outstanding); overall estimate 78–79%. No new host permission or change to persona.

0.34.0: cached research queries are accessible without provider availability, even in non-active enabled checkpoints; bounded two-query batch persists each result and returns a pending suffix on refusal; recovery returns a structured resume plan and current provider readiness. Long research estimated 88% (previously 80%), natural dialogue continuation 57% (previously 55%; guidance only). Equal-weight total 79.6%, rounded 80%. Host deadline and live desktop acceptance unchanged.

0.34.1 candidate: music commands compare live track metadata and duration to the published session before dispatch, refusing stale requests and refreshing the snapshot. Research batch preflight refusals now preserve the current unstarted query in the pending suffix and report actual network invocation/attempt counts. No new permission; overall estimate remains 80%.

0.35.0: named project resolution is independent of unsolicited suggestion filters; routine suggestions suppress existing covering draft/approved skills and respect persistent explicit pattern feedback. Auto Assistant estimate 88% (84 previously), natural dialogue continuation 62% (57 previously), personalization 94% (92 previously). Equal-weight overall 80.6%, rounded 81%. No claim of autonomous host conversation turns or live desktop validation.

0.36.0: fixed-offset daily/weekly reminders with atomic next-occurrence advancement, restart recovery, backlog skipping, migration and series cancellation. Auto Assistant estimate 94% (previously 88%); natural dialogue continuation remains 62%. Equal-weight arithmetic mean 81.1%, rounded 81%. Actual host routing, DST-aware calendar recurrence and exact original plugin parity remain unverified or out of scope. Desktop acceptance unchanged; Core CI passes on Linux/Windows/macOS, Native SDK and verified bundle pass.

0.37.0 candidate: direct opt-in reminder speech with saved-command precedence, shared native speech slot and short greetings. Preserves the Windows migration-test handle fix (earlier 0.36.0 CI failed during temporary file cleanup). Auto Assistant estimate 96% (94 previously), overall 81.25%, rounded 81%. No additional dialogue percentage until live behavior verified; desktop acceptance remains 20%.

0.38.0 candidate: a read-only local proactive brief combines active project/research checkpoints, pending and uncertain reminders, and evidence-backed routine proposals. Model guidance calls it only when the user asks to continue/what needs attention and no target is clear; named projects resolve directly and casual chat is left alone. No network, auto-resume, command execution, notification or scheduling. Auto Assistant 97%, natural dialogue continuation 66%, equal-weight overall 81.67%, rounded 82%; desktop acceptance remains 20%.

0.39.0 candidate: optional automatic verified GitHub staging independent of a native listener; reuse revalidates existing staged files, corrects the stale speech permission allowlist and reports preparation status. Updates estimate 90% (75 previously); equal-weight overall 82.92%, rounded 83%. Local-file import still requires the user and installed trusted official CLI; actual desktop acceptance unchanged.

0.40.0 candidate: durable explicit enum-only preference overrides, reset and fallback, combined dialogue guidance and configured proactive lookback. No raw conversation capture or additional permission. Personalization estimate 96% (94), natural dialogue continuation 70% (66); equal-weight overall 83.42% (83 rounded). Desktop validation remains 20%; actual Astra tool selection and behavior require live testing.

0.41.0 candidate: bilingual keyword concepts and symptom ranking, visible historical outcome signals and diagnosis guidance; playlist overview/move and save-current-track. Technical knowledge 86% (80), Music Controller replacement 85% (82). Equal-weight overall 84.17% (84 rounded). Live desktop acceptance remains 20%; actual service catalogue/playback and model behavior unverified.

0.42.0 candidate: recovery includes completed records, targeted journal lookup, explicit revision-checked reactivation without rewriting the research plan, and consistent research routing and project autosave metadata. Long research 93% (88), natural dialogue continuation 74% (70). Equal-weight overall 84.92% (85 rounded). Desktop validation remains 20%; actual provider and model behavior require acceptance testing.

0.43.0 candidate: temporary explicit activity context with expiry, combined preference and brief integration, correct reminder ordering before truncation, scoped routine proposals and partial brief on project failure. Personalization 98% (96), natural dialogue continuation 78% (74), Auto Assistant 98% (97). Equal-weight overall 85.50% (86 rounded). No foreground tracking or native notification changes; desktop acceptance remains 20%.

0.44.0 candidate: on-demand Windows process status limited to explicitly registered app executable names, exact image-path matching, current binary hash check and explicit unverified state for access-denied paths. No foreground tracking or process control. Technical integration 90% (88), natural dialogue continuation 80% (78). Equal-weight overall 85.67% (85.7 rounded). Desktop acceptance remains 20%; actual Windows API behavior must be tested on the owner's PC.

0.45.0 candidate: complete native app allowlist lifecycle (explicit register, on-demand status, owner-approved launch request, explicit unregister/revoke pending requests). No launch on registration and no process termination. Technical integration 92% (90), equal-weight overall 85.83% (85.8 rounded). Desktop acceptance remains 20%; actual Astra tool selection and Windows UX require owner-PC acceptance.

0.46.0 candidate: restores 0.43.0 features lost in a stale-base tree update; merges app additions and their tests; combined diagnostic context. Approximate feature readiness 86%; desktop validation unchanged at 20%. Do not count regression repair as new feature progress. All future tree writes must use the exact current parent tree and verify retained files.

0.47.0 candidate: nine diagnostic scenarios (previously four), bilingual advisory routing with ambiguity handling and combined context, incomplete Windows process enumeration detection. Estimated overall readiness ~87%, desktop validation remains 20%; actual Astra tool selection and Windows API behavior still require live testing.

0.48.0 candidate: cross-field music retrieval and ranking, random selection across all saved matches, safe playlist rename, relative seek using live timeline, and clearer native playback routing. Music replacement estimate 89% (85), overall ~87.5%; live desktop validation stays 20%. No catalogue/account/direct saved-track playback integration.

0.49.0 candidate: compact situation-specific guidance and purpose-specific proactive context, with reduced unrelated lookups and an advisory next-item selector. Dialogue readiness estimate 85% (80), overall ~88%; desktop validation remains 20%. Actual model tool selection and conversational quality are not verified by unit tests.

0.50.0 candidate: Windows resource measurements, targeted application status/catalog and explicit hash refresh, combined Linux overview runbook, corrected 0.49 SDK assertion. Estimated readiness ~89%; desktop acceptance remains 20%. CPU sample covers the processor group exposed by GetSystemTimes, not GPU or per-process measurements. Normal native approvals remain unchanged.

0.51.0 candidate: named project timeline recovery with revision consistency, optional explicitly scoped published technical history, topic search over enabled saved checkpoints, 15 desktop acceptance scenarios. Implementation estimate ~89.5%; desktop acceptance remains 20% until observed on the owner's PC.

0.52.0 candidate: structured project-scoped diagnostic memory, explicit partial observation updates, per-stage timestamps, case revision conflicts and cleanup. Estimated implementation readiness ~90%; desktop acceptance remains 20%. No background measurement or automatic continuation.

0.53.0 candidate: grouped research source review, filtered reuse and explicit bounded refusal recovery with audit. Estimated implementation readiness ~90.5%; desktop acceptance remains 20%. No native host search limit change or live paid API validation.

0.54.0 candidate: targeted media context and saving current track, direct return greeting respects explicit quiet activity, acceptance scenario A18. Implementation estimate ~91%; desktop acceptance remains 20%. Native speech, live playback and actual host latency require acceptance.

0.55.0 candidate: native-first playback handoff, exact saved track retrieval, targeted reported playback verification, acceptance A19. No service-account API or independent UI control implemented; actual native tool availability and playback require desktop testing. Estimated feature readiness ~91%; desktop acceptance remains 20%.

0.56.0 candidate: verified operator backup of known state files, representative legacy schema migration regression test, current installation/rollback guide and acceptance A20. Desktop import, native settings retention and actual backup/restore remain unverified. No automatic restore or silent import.

1.0.0 installation baseline: feature freeze, backup format 2 with handoff authorization invalidation, legacy backup compatibility and packaged preflight. Existing engineering estimates retained except updates/maintenance 98 (was 96), native integration 97 (was 96). Categories: native character 100, project memory 99, personalization 98, Auto Assistant 98, technical diagnostics 98, long research 98, updates 98, technical knowledge 96, native integration 97, music 94, dialogue 88, desktop acceptance 20. Arithmetic mean 90.33%; implementation-only mean 96.73%. Prior rounded ~92% overstated the arithmetic mean. All remain estimates; no desktop acceptance increase until observed. This is a freeze for installation, not production certification.

1.0.2: opt-in window discovery, physical bounds and per-window DPI, targeted desktop music handoff. No new package dependencies or host permission IDs. Real mixed-DPI/native UI behavior remains to be validated; no automatic desktop clicks implemented.

1.0.3: targeted bounded UI Automation read-only control inspection and clearer update status/import path. No new Python dependencies. Native UI interaction and live UIA results need desktop acceptance; no direct button invocation.

1.0.4: address observed live 1.0.3 failures: IME helper filtering, bounded raw accessibility fallback, one-call app+control inspection and native Unicode/text verification guidance. Actual native input/batch availability and Electron RawView behavior are unverified. Window inventory and native restore confirmed on owner's PC; plugin control inspection previously empty.

1.0.5: optional external Microsoft WinApp CLI read-only adapter, focused Unicode ValuePattern entry with exact local verification and separate opt-in. Research links recorded. No global input or generic batch executor. Real Electron provider and WinApp CLI compatibility not yet verified.

1.0.6: implemented opt-in bounded exact-window semantic UIA batches, waits, verified Edit updates, sequential progress reporting, tests and acceptance A25. Managed provider live compatibility unverified; no learned scenario persistence yet.

1.0.7: optional persistent semantic UI templates with parameterized literal input, exact foreground app preview, revision control and explicit reported outcomes. Existing backup covers the table. No automatic replay or native approval bypass. Actual UIA execution remains desktop acceptance.

1.0.8: scoped semantic selectors, relative window region metadata, exact value assertions, stricter helper result validation and monotonic scenario revisions. No added dependency or settings. Live Electron support remains unverified; alternative WinApp CLI action execution not included.
