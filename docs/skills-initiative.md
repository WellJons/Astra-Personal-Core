# Skill Factory and initiative (prototype)

A skill is a declarative, immutable composition of existing read-only tool IDs. It is not Python generation or shell execution. Current tools: system.info, system.disk. Operator reviews exact hash, then prepares and explicitly starts each run. Each run has an independent ID and durable step results; never retry the same ID after interruption. Revocation prevents new execution and stops subsequent steps, not an already running call. Local administrator and database access are trusted.

```powershell
py -3.12 -m personal_core.skills --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" propose work my-health system.info system.disk
py -3.12 -m personal_core.skills --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" review work SKILL_ID accept --hash HASH --confirm
py -3.12 -m personal_core.skills --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" prepare work SKILL_ID --hash HASH
py -3.12 -m personal_core.skills --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" execute work RUN_ID --hash HASH --confirm
```

Replace IDs and hash with actual output. Inspect and revoke via matching subcommands. If interrupted and worker confirmed stopped, use interrupt work RUN_ID --worker-stopped.

Initiative analyzes only completed local tasks in the selected profile, by default at least three successful uses over two or more distinct dates within 14 days. Suggestions do not write proposals or schedule anything. No keystroke logging, screen monitoring, cloud calls or automatic background work.

```powershell
py -3.12 -m personal_core.initiative --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" work
```

Native plugin may preview a declarative skill; it cannot approve, register, execute, or access task history. New Python implementations require separate engineering review and isolated tests, not automatic installation.
