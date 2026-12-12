# Applications and projects

Windows launch is an explicitly approved local action. Register a trusted ordinary executable by absolute path. No scripts, shell, arguments, administrative elevation or auto execution. Hash changes require re-registration. The operator must approve each pending launch once; the Astra tool only creates a pending request, never starts a process. Native confirmation controls remain unchanged. The denylist is not a sandbox and hashes are not malware checks. Only register binaries and directories you trust; a concurrent filesystem modification cannot be ruled out. A successful process spawn does not prove a window appeared.

```powershell
py -3.12 -m personal_core.apps add editor "C:\Path\To\Editor.exe" --confirm
py -3.12 -m personal_core.apps request editor
py -3.12 -m personal_core.apps pending
py -3.12 -m personal_core.apps approve REQUEST_ID --confirm
```

Use actual paths and IDs. A pending request expires after five minutes. Removing an alias revokes pending requests. If interrupted after claiming a request, it cannot be replayed automatically. Separate database under LOCALAPPDATA, not shared with Mac or Git. No credentials. No automatic process termination.

Git summary uses a trusted registered project and local Git installation, no network fetch, remote URL, checkout, commit or push. Branch, HEAD and divergence from local tracking refs only; upstream counts may be stale. Working tree changes are not checked. Git configuration and trusted repository paths remain operator responsibilities.

```powershell
py -3.12 -m personal_core.projects --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" development my-project
```

Requires previously registered project workspace. Real Git metadata test uses a temporary repository. Windows process launch is mocked in automated tests; live launch and desktop plugin registration remain unverified.
