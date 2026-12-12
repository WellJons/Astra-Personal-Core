# Оценка результатов диагностики

Нативный инструмент personal_evidence_schema показывает идентификаторы этапов и допустимые значения. personal_assess_evidence принимает тему и JSON-строку наблюдений. Использовать только фактические результаты проверок, полученные через штатные разрешённые инструменты Astra или от пользователя. Отсутствующий результат считается unknown, а не pass. Нельзя считать ответ инструмента независимым измерением.

Темы: rtsp, republish, vpn, smtp. Значения pass, fail, unknown; not_applicable только на явно необязательных этапах. При раннем fail и позднем pass требуется сверка времени, узла и маршрута, а не автоматическое объявление причин. Никаких соединений, секретов, адресов, логов или изменений конфигурации в аргументах. Не передавать выдуманные наблюдения как факты.

Пример синтетического теста:
```powershell
py -3.12 -m personal_core.evidence republish
```

Сценарий: source=pass, local_stream=pass, transport=pass, republish=fail, receiver=unknown. Ожидается reported_failure, а не подтверждённая причина и не восстановление. Необязательная отправка SMTP не инициируется. Даже reported_checks_passed не является доказательством исправности всей услуги.

Модель сохраняет штатный характер. Отдельный локальный анализатор не использует модель и не выполняет команд.


0.46.0: personal_diagnostic_context combines guide, schema and assessment, with optional scope-limited published lessons. It never measures or executes commands. Empty lesson query skips history; a history failure does not invalidate current observations. Prefer one combined call when multiple components are needed.


0.47.0 adds dns, https, wifi, windows_app and clock. The bilingual personal_diagnostic_route tool suggests scenarios from short keywords, with no network or command execution. Multiple matches remain ambiguous; a single match returns combined context with unknown observations. Optional stages depend on the actual task; do not mark required observations passed without evidence.


0.52.0: personal_diagnostic_case stores only explicitly reported enumerated stage states and report timestamps, grouped by exact project and case ID. Save merges supplied stages with optimistic case revision; new incidents require a new case ID. Historical observations must not be presented as current measurements; project revision changes are flagged. personal_diagnostic_cases lists metadata only; work recovery includes that catalog. Disabled projects cannot be accessed; removing a project removes its cases. Up to 12 cases per project. No raw logs or automatic probing.
