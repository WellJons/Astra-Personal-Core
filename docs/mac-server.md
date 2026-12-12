# Mac mini: память и файлы

Экспериментальный API памяти (Python 3.12, без модели и Docker). Mac mini хранит SQLite на собственном диске, а Windows обращается через SSH-туннель. Не размещать базу на SMB и не открывать HTTP-порт в интернет. Включение Remote Login на Mac и выдача SSH-доступа выполняются владельцем.

На Mac, из корня репозитория:

```bash
python3.12 -m personal_core.server --tokens "$HOME/.astra-core/tokens.json" --init-tokens
python3.12 -m personal_core.server --tokens "$HOME/.astra-core/tokens.json" --db "$HOME/.astra-core/core.sqlite3"
```

Файл токенов создаётся один раз; хранить вне Git и не пересылать в чат. На macOS проверить права 600. Для Windows использовать только токен нужного профиля, не весь файл. Запуск из терминала пока не автозапуск.

На Windows, отдельное окно PowerShell (заменить mac-user и mac-host фактическими именами):

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 mac-user@mac-host
```

Проверить SSH host key при первом подключении по доверенному каналу. Не выключать проверку ключа.

Клиент Python, токен вводится через getpass:

```python
from getpass import getpass
from personal_core.remote import RemoteMemory
memory = RemoteMemory(getpass("Scope token: "))
print(memory.search("пример"))
```

Один токен соответствует одному профилю; смена scope через JSON запрещена. Это ограничение API, не изоляция от администратора Mac. Нет TLS внутри loopback, поэтому удалённый доступ только через доверенный SSH-туннель. Нет автоматического экспорта данных в Astra, rate limit, автозапуска или production hardening. Бэкапы SQLite — через штатный backup API, не копирование активного файла.

Файловый сервер: использовать встроенный File Sharing (SMB) в macOS с отдельной учётной записью, явно выбранными общими папками и минимальными правами. Папку токенов и SQLite не публиковать. Интеграцию файлов с Astra добавим после проверки разрешений.
