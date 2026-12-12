# Astra Personal Core

Персональное расширение Astra Desktop: нативный интеллект, голос и характер Астры по существующей подписке. Windows — основная платформа; отдельный Mac mini, сервер или локальная модель для Personal Core не требуются.

## 1.0.8
- Batch selectors can narrow exact name/type by observed named ancestor and relative top/middle/bottom region, without saved coordinates or choosing an arbitrary match.
- Added read-only exact Edit value assertions and final-condition reporting; provider invocation is still not application outcome verification.
- Scenario revisions no longer repeat after removal/recreation. Expect-value templates use the same literal input placeholder.
- Existing managed UIA inspection reports relative regions. No new dependencies or settings.

## 1.0.7
- Optional local app scenario memory: save explicitly requested semantic templates, list by app/task, prepare a preview for the exact foreground executable, record owner-reported outcomes and revise/remove by revision.
- Literal text inputs are substituted at preview time, not stored; no coordinates, saved execution consent or automatic replay. Existing core.sqlite3 backup covers templates.

## 1.0.6
- Opt-in bounded desktop UIA batch: up to ten exact named invoke, wait_for or verified literal Edit operations within one foreground window. Re-resolve controls for each step, stop on ambiguity/focus change/failure, no automatic replay.
- Separate text-entry opt-in is still required. Uses fixed Windows helper, no new mandatory dependencies. Invoke status is not proof of application outcome.

## 1.0.5
- Optional Microsoft WinApp CLI accessibility reader (operator installs CLI separately); compact target-window projection with fallback to managed UIA.
- Explicit focused Edit ValuePattern literal text entry and exact local verification; separate opt-in, no global keyboard injection, no clipboard or submit.
- Research references: Microsoft WinApp CLI, FlaUI and FlaUI-MCP, Windows MCP, pywinauto. No bundled external agents or new mandatory dependencies.

## 1.0.4
- Filter known Windows IME helper windows, even in hidden-window listings; report window class and excluded count.
- Single bounded UIA inspection attempts RawView after an empty ControlView; explicit native fallback on empty results. Combined app discovery and control inspection via personal_desktop_inspect.
- Native-first text entry guidance: Unicode/paste/SetValue where available, verify actual text, prefer one supported sequence over per-character calls. No independent input injection or automatic restore.

## 1.0.3
- Targeted, bounded read-only UI Automation inspection of one current desktop window using a fixed Windows built-in helper, compact interactive controls and pattern availability, no new dependencies.
- Update check reports verifier availability and manual import instructions. No automatic import or arbitrary shell access.

## 1.0.2
- Opt-in, on-request Windows top-level window discovery independent of media sessions; compact app-name filtering, paging, foreground/minimized/cloaked state, PID, executable basename and physical bounds where supported.
- Native desktop music handoff includes matching window candidates in the same tool call when enabled.
- Uses Windows APIs without additional dependencies; no automatic clicking, screenshot capture or background window monitoring. Native accessibility actions still perform interaction.

## 1.0.1
- Desktop-first music handoff, explicit browser destination, no assumption that a missing media session means a closed application.
- Prefer the configured exact player for ordinary music commands and reject implausible near-zero media timelines for seeking.
- Addresses desktop acceptance findings; actual native UI invocation remains host-dependent.

## 1.0.0 — feature-complete baseline for desktop acceptance
- Freeze the feature set for the first full desktop installation; live acceptance still required.
- Include the seventh known SQLite store (handoffs) in backup format 2, revoke copied one-time handoff authorizations, retain verification of legacy format 1 backups.
- Preflight recognizes both source and packaged entrypoints.
- See [installation](docs/install.md), [maintenance](docs/maintenance.md), [desktop acceptance](docs/desktop-acceptance.md), and [release scope](docs/release-1.0.md). Install only the published CI-verified bundle from GitHub Releases. No Astra catalogue publication or silent import.

## 0.56.0
- Operator-only verified backup of known local profile and six SQLite stores, with SHA-256 manifest and offline verification. No overwrite or automatic restore.
- Regression test for representative older checkpoint/journal schema migration, preserving saved project and research records.
- Updated installation and rollback instructions for verified GitHub local-import bundles.

## 0.55.0
- Native-first playback handoff for a requested title/artist or exact saved track ID, using the configured service unless explicitly overridden.
- Targeted Windows playback verification with title/artist and reported playing state, distinguishing title-only matches, mismatches and unavailable metadata.
- No separate streaming login, new host permissions or duplicate desktop controller; actual native browser/app interaction depends on installed host capabilities.

## 0.54.0
- Targeted media snapshots for the current, preferred or exact known player; avoid unrelated metadata lookups and reject ambiguous targets.
- Saving the current track reads only the current media session.
- Direct native return greetings respect explicitly selected rest/gaming activity; reminder speech and saved-command routes remain unchanged.

## 0.53.0
- Saved research source review: exact URL grouping, keyword filter, query provenance, pagination and remaining journal capacity.
- Explicit bounded retry of a prior quota/rate-limit/auth refusal after provider recovery, with previous refusal audit. No automatic replay of pending, uncertain or completed requests.

## 0.52.0
- Structured diagnostic cases attached to enabled projects, with explicit stage observations, per-stage report timestamps, independent revisions, and recovery of the next diagnostic check.
- Case isolation, explicit removal, project revocation and cleanup; project recovery lists saved diagnostic cases without reading unrelated observations.

## 0.51.0
- Named project recovery with recent saved revisions, changed-field indicators and optional explicitly scoped published technical lessons; research recovery reuses saved search results.
- Explicit topic search over latest owner-enabled non-research checkpoint summaries, next steps and blockers, returning identifiers rather than full unrelated content.
- Desktop acceptance scenarios and evidence recording guide.

## 0.50.0
- Windows aggregate live resource snapshot (CPU, RAM, uptime and power) via native APIs under existing diagnostics opt-in; individual unavailable measurements remain explicit.
- Registered application catalog, targeted status and explicit same-path binary refresh with old pending requests revoked; normal launch approval unchanged.
- Combined seven-step linux-overview SSH preview for health and network in one authorized connection.
- Fix contradictory proactive-brief SDK assertion from 0.49.0.

## 0.49.0
- Compact situation-specific dialogue guidance (chat, work, research, music, diagnostics or general), keeping native persona and approvals intact.
- Purpose-specific proactive brief: continuation skips reminders and routine queries, attention prioritizes actionable reminders and applicable routine proposals; ambiguous project candidates are not auto-selected.
- Existing general/overview defaults remain available; the host must choose the relevant tool arguments.

## 0.48.0
- Local music library cross-field keyword matching, relevance ranking, match totals, random selection across all matching entries, and atomic playlist rename without merging.
- Relative seeking via the existing Windows fallback, based on the live timeline and its valid range, not a stale model-calculated position.
- Prefer native playback actions; distinguish a saved-track search URL from actual playback.

## 0.47.0
- Nine read-only diagnostic topics, including new DNS, HTTP/HLS, Wi-Fi, Windows app and clock synchronization scenarios.
- Bilingual symptom routing returns one context for a single match, candidates for ambiguous symptoms, or a supported-topic list; no automatic execution or diagnosis.
- Incomplete Windows process enumeration is reported as unavailable instead of a false stopped status.

## 0.46.0
- Restore 0.43.0 activity context, scoped initiative and prioritized reminders without losing 0.44/0.45 app features.
- Combined read-only diagnostic context for RTSP, republish, VPN and SMTP: guide, observation schema, assessment and optional published historical lessons in one call.

## 0.45.0
- Complete owner-managed local app allowlist workflow: register an exact executable by full path, inspect running state, request a launch through the existing owner-approval flow, and unregister an alias (revoking pending launch requests).
- Registration and removal require explicit user intent. Registration never launches; launch requests remain pending for owner approval; removal never stops an already running process.

## 0.44.0
- On-demand Windows status for only owner-registered applications, matching exact executable image paths and checking the registered binary hash. Reports running, not running, running-unverified, or changed binary.
- No background process monitor, foreground-window tracking, window titles, command-line capture, file access or process launch/termination. Existing local registration and owner approval remain unchanged.

## 0.43.0
- Explicit temporary activity mode (work, development, gaming, personal, rest), persisted locally until expiry or clear; included in combined response preferences and proactive brief. No app tracking, notification changes or autonomous actions.
- Proactive reminders are ranked before truncation, so uncertain/missed items cannot be hidden behind numerous future reminders. Mode limits unrelated routine proposals, not urgent reminders. Independent project-store failures preserve the rest of the brief.

## 0.42.0
- Research recovery now includes up to three completed search records and exact-query journal lookup, independent of provider availability.
- Explicit reactivation of interrupted research preserves findings, sources and pending questions; quota/error require a resolved blocker. No automatic replay.
- Research continuation suggestions use full recovery, and named project resolution includes autosave status without a second lookup.

## 0.41.0
- Bilingual technical keyword matching, symptom relevance, explicit historical outcome signals, and guidance to avoid repeating failed diagnostics. Owner-reviewed knowledge boundaries unchanged.
- Local playlist overview, move by track ID without destructive duplicate merging, and explicit save-current-track using one Windows media snapshot. Existing opt-ins; no streaming account access or new permissions.

## 0.40.0
- Persistent, explicitly requested response preference feedback: language, detail, command format, initiative and work-continuation mode. Local enum-only database; no chat logging, model retraining, or persona override. Saved overrides take precedence over base preferences until reset.
- Combined dialogue/preference guidance discourages duplicate calls and forced conversational endings. Current-turn instructions take priority.
- Proactive brief now respects the configured continuation lookback period. No new native permissions.

## 0.39.0
- Optional automatic preparation of newer GitHub releases without a saved command or SSH: checks metadata, downloads and verifies through the locally installed official CLI. Existing verified files can be reused after revalidation. Manual Astra import still required.
- Fixed outdated updater permission allowlist to accept existing native speech permission; rejects unexpected capabilities/entrypoint. No new permission IDs.

## 0.38.0
- Added a read-only proactive brief combining active project/research checkpoints, pending and uncertain reminders, and evidence-backed routine suggestions.
- Astra is guided to consult it only when the user asks to continue/what needs attention and no single target is clear; named projects use direct resolution, and casual chat is not interrupted.
- The brief uses local saved state only: no web calls, auto-resume, command execution, notification or scheduling.

## 0.37.0
- Optional direct native voice for reminders, with saved-command precedence and shared greeting/reminder speech slot. Shorter greetings without forced closing questions. Preserves Windows SQLite migration-test fix.

## 0.36.0
- Persistent daily and weekly reminders with fixed-offset scheduling, automatic advancement, stale-occurrence skipping, series cancellation and backwards-compatible SQLite migration. Reuses the existing opt-in native reminder trigger; no new permissions.

## 0.35.0
- Resolve explicitly named projects by alias/title even outside the suggestion horizon; ambiguous names return matching labels, and blocked/paused/done states remain intact.
- Routine suggestions avoid duplicates covered by draft or approved skills and support persistent explicit snooze/dismiss/restore feedback.
- Native persona unchanged; no additional permissions or background chat.

## 0.34.1
- Research batches now keep the current query in the pending suffix when a preflight refusal (provider disabled/busy/auth/cooldown or inactive project) prevents reservation or network access. Results report whether a provider call actually occurred and how many queries were attempted.
- Music transport commands verify live track metadata and duration against the published Windows session before dispatch; stale commands are refused and the provider refreshes its snapshot.

## 0.34.0
- Saved research results are reusable without an active Brave provider, including blocked or completed checkpoints; owner-disabled projects remain inaccessible.
- Added a two-query persistent research batch tool with per-query commits, partial-result return and stop-on-refusal semantics; no automatic retries or new permissions.
- Recovery returns a structured resume plan, query status groups and current provider readiness.

## 0.33.0
- Added native seek, shuffle and repeat support through Windows media sessions and the native Astra music provider, with capability/seek-range checks and stale snapshot protection. Existing basic transport remains available.
- Synchronized the installation preflight with the music capability and reject runtime/manifest mismatches before staging.

## 0.32.0
- Added the official Astra music_provider capability for Windows system media sessions. The native music hub can show current title/artist/album and control play, pause, next and previous when Media fallback is enabled.
- No account login, browser scraping, catalogue search, or direct service playback is claimed; those stay unavailable until an official service adapter is configured.
- Fixed manifest/module version drift: staging and bundle verification now fail if plugin.toml and personal_core.__version__ differ.

## 0.31.1
- Fixed cancellation during the SQLite due-reminder claim: the worker is allowed to finish and any un-fired claim is released, so disabling/re-enabling the listener in the same Astra process cannot strand a reminder in dispatching state.
- Added a regression test that cancels during a deliberately blocked claim, then verifies the reminder can still be delivered once.

## 0.31.0
- Added persistent one-time reminders with local storage, list/cancel tools, opt-in delivery through a saved native Astra command, and no new host permission IDs. No chat messages, recurring schedules or automatic command execution.
- Strengthened continuation guidance: resume active work instead of status-only replies, keep casual chat natural, and report real blockers without inventing timeouts.
- Initiative proposals now include the exact evidence window and latest successful observation. See [local reminders](docs/reminders.md).

## 0.30.0
- Exposed fixed Linux SSH runbooks as one composite remote command for the native SSH connector. This reduces separate command calls while preserving target selection and the connector's normal approval; preview does not execute.
- Dialogue guidance now directs Astra to use evidence-backed initiative suggestions for genuine recurring workflows and batch fixed read-only SSH checks when relevant.

## 0.29.0
- Approved diagnostic skill runs now populate minimal local task-audit records (tool, outcome, skill/run reference; no raw output), enabling the existing initiative engine to detect repeated successful checks across multiple days.
- New model-facing `personal_initiative_suggestions` reads that local history and returns evidence-backed routine proposals only; no automatic execution or scheduling.

## 0.28.0
- Техническая память учитывает явно подтверждённые результаты применения решений: помогло, не помогло, не подошло. При равной релевантности успешные решения показываются выше; неудачи видны в результатах.
- Отзывы привязаны к точной версии записи и обезличенному идентификатору случая. Панель показывает статистику и позволяет её сбросить.

## 0.27.0
- Разрешение на сохранение промежуточных итогов отдельно для каждого проекта, выключено по умолчанию. Сохранение только при вызове инструмента, без фонового чтения чатов.
- Поиск разрешённых проектов по названию и восстановление исследовательского плана вместе с индексом запросов без обращения к поисковику.

## 0.26.0
- Персональные значения по умолчанию: русский язык, однострочные PowerShell/SSH-команды, уместная инициативность и продолжение ясной многошаговой работы в текущем ответе. Родная личность и голос Астры не переопределяются.
- Отдельная подсказка модели для естественного диалога: не заканчивать ответы пустыми прощаниями, не задавать обязательный вопрос в конце, не останавливаться после одного микроизменения, честно сообщать о лимитах.
- Контекстное продолжение проектов: сводка, препятствия, следующий шаг и исследовательские выводы; срок актуальности настраивается от 14 до 180 дней.
- Важно: настройки доступны модели только при вызове инструмента. Плагин не может внедрять скрытую историю чата или менять дедлайн модели Astra.

## 0.25.0
- Нативный SDK 0.6.5: тридцать инструментов для чата Astra, включая одобренные текстовые пакеты и запрос запуска приложения.
- Настраиваемый локально профиль: язык, подробность, формат команд, инициативность; диагностика по согласию.
- SQLite: память по профилям, задачи, журнал переходов, проверяемые резервные копии.
- Авторизованный API памяти Mac, доступ только через SSH-туннель, токены разделены по профилям.
- Диагностический адаптер прежнего Edward Bridge для синтетической проверки, отдельно от нативного плагина.
- Локальные системные инструменты без произвольного shell.
- Пакетные операторские SSH-сценарии, проверенная библиотека опыта, планы с одноразовым подтверждением точного хеша и локальный выбор контекста.
- Skill Factory: композиция существующих диагностических инструментов, отзыв одобрения и журнал запусков. Локальные предложения на основе повторяющихся успешных задач.
- Локальная панель: предпочтения, память, ручной каталог устройств и инвентаризация Windows. Проверка готовности установки.
- Рабочие пространства и проекты: ограниченный локальный поиск файлов, предпросмотр UTF-8, одноразовая передача выбранного текста в Astra после подтверждения.
- Git: локальная ветка, HEAD, расхождение с tracking refs. Каталог приложений Windows и очередь запросов запуска с локальным подтверждением.
- Нативные настройки предпочтений и два действия для редактора команд Astra. Штатные функции имеют приоритет, собственные утилиты — резервный вариант.
- Характер и голос остаются штатными; старое поле tone не передаётся модели. Русские подписи настроек, источник профиля и справочник диагностики RTSP, републикации, VPN, SMTP.
- Оценка фактических диагностических наблюдений: проверенные, неудачные, неизвестные этапы, проверка согласованности, следующий шаг без ложного подтверждения первопричины.
- Техническая библиотека: черновики из Astra, проверка и отдельное разрешение повторного использования, поиск по словам, отзыв доступа.
- Музыкальные поисковые ссылки и три действия редактора команд: поиск музыки, состояние бездействия текущей Windows-сессии, подсказки для фокуса/перерыва/проекта. Без DOM и фонового наблюдения.
- Контекст проектов: краткие записи с ревизиями, владелец разрешает доступ отдельно для каждого проекта, история и отзыв. Действие обнаружения возвращения после бездействия по вызовам штатного редактора.
- Продолжение исследований: план этапов, сохраняемые промежуточные факты, ссылки, открытые вопросы и причина остановки; рекомендации естественного продолжения диалога без изменения характера.
- Опциональный нативный триггер возвращения после бездействия: выключен по умолчанию, работает только при наличии сохранённой команды. Новое разрешение fire_trigger. Локальный анализатор категорий ошибок поиска без вывода логов.
- Проверка обновлений из публичного GitHub Releases без аккаунта и SSH, штатное действие редактора, опциональный фоновый триггер и отдельная локальная загрузка с проверкой. Без публикации в каталоге Astra.
- Windows media fallback: список активных медиасессий и точное управление выбранным плеером (play/pause/next/previous) с отдельным opt-in. Штатные инструменты Astra имеют приоритет.
- Контекстная инициативность: до трёх незавершённых дел, исключение пауз и квот, отзыв/отложенное предложение для конкретной ревизии, нативное действие для сценария возвращения. Ничего не запускает автоматически.
- Нативный резервный провайдер Brave Search: официальный API, отдельный ключ в настройках, ограничение времени, обработка квот и ошибок, штатный fallback Astra. По умолчанию выключен.
- Опциональное голосовое приветствие через официальный Speak RPC без отдельной команды, с приоритетом пользовательского сценария и без повторной попытки при отказе.
- Журнал исследований: явный запрос Brave для разрешённого проекта, сохранение результатов и повторное чтение без повторного вызова API, просмотр в локальной панели.
- Музыка: предпочитаемый плеер, stop/toggle, действие редактора и локальная коллекция с именованными списками, поиском и ссылками на выбранный сервис. Без доступа к музыкальному аккаунту.
- CI на Windows, macOS, Linux; отдельный CI для SDK.

## Документация
- [Журнал поиска](docs/research-journal.md)
- [Голосовой компаньон](docs/voice-companion.md)
- [Провайдер системной музыки Astra](docs/music-provider.md)
- [Резервный поиск](docs/search-provider.md)
- [Продолжение незавершённых дел](docs/continuation.md)
- [Естественный диалог и ограничения продолжения](docs/dialogue.md)
- [Медиасессии Windows](docs/media.md)
- [Обновления](docs/updates.md)
- [Фоновый триггер и диагностика тайм-аутов](docs/return-monitor.md)
- [Продолжение исследований](docs/research.md)
- [Контекст проектов](docs/checkpoints.md)
- [Замена функций отключённых плагинов](docs/companion.md)
- [Техническая библиотека](docs/knowledge.md)
- [Оценка диагностики](docs/evidence.md)
- [Сборка](docs/bundle.md)
- [Astra First: reuse and integration policy](docs/astra-first.md)
- [Приложения и Git-проекты](docs/apps-projects.md)
- [Файлы, проекты и одноразовая передача](docs/workspaces-handoff.md)
- [Локальная панель](docs/dashboard.md)
- [Подготовка установки](docs/install.md)
- [Skill Factory и инициативность](docs/skills-initiative.md)
- [Планы и контекст](docs/plans-context.md)
- [SSH-сценарии](docs/ssh-runbooks.md)
- [Библиотека опыта](docs/experience.md)
- [Нативный плагин и настройки](docs/native-plugin.md)
- [Mac mini: сервер памяти](docs/mac-server.md)
- [Архитектура](docs/architecture.md)
- [Резервное копирование и восстановление задач](docs/maintenance.md)

Python 3.12, стандартная библиотека для ядра; SDK устанавливается отдельно для плагина.

```powershell
py -3.12 -m unittest discover -s tests -v
py -3.12 -m personal_core.profile show
py -3.12 -m personal_core --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" remember personal preference "Краткие ответы"
py -3.12 -m personal_core --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" search personal "Краткие"
```

## Границы
Версия 0.9.0 установлена и три инструмента вызваны в реальной Astra Desktop по результату пользовательской проверки. Версия 0.10.0 и Mac-сервер требуют живой проверки. Настройки доступны модели через инструмент, автоматическая инъекция контекста не реализована. Никакой автоматической выгрузки личной памяти. Одноразовый текстовый пакет допускается только после явного одобрения владельцем; не передавать секреты или данные клиентов. Настройки и базы не коммитить. Профили SQLite — логическое разделение, не граница безопасности от администратора. Общий контекст старого Astra Bridge не изолирован. Не смешивать с активной игровой сессией; синтетический тест расходует кредиты только с явным согласием.

Следующее: проверка сборки официальным CLI, реальная регистрация SDK, проверка штатного редактора команд и списка доступных функций на установленной Astra, затем заполнение только подтверждённых пробелов.
