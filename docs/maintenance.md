# Обслуживание (оператор)

Резервная копия через SQLite backup API, без перезаписи существующей копии. Проверяется integrity_check. Хранить на защищённом диске или в каталоге резервных копий Mac, не в Git и не в публичной SMB-папке. Бэкап содержит все профили и чувствителен. Автоматический график ещё не добавлен.

```powershell
py -3.12 -m personal_core.maintenance --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" backup "$env:LOCALAPPDATA\AstraPersonalCore\backups\core-001.sqlite3"
py -3.12 -m personal_core.maintenance --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" interrupted development
```

Если процесс точно остановлен, можно явно пометить конкретную running-задачу uncertain: команда mark-uncertain PROFILE ID --worker-stopped. Это не повторяет её, не утверждает успех и не отменяет внешние эффекты. Не применять к работающему исполнителю. Проверить внешний результат вручную.
