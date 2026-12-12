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


## 0.44.0 registered app status

On explicit request, Windows can enumerate process IDs but opens/query image paths only for executable basenames already present in the owner's local app allowlist. It compares exact normalized image paths with registered paths and checks the current on-disk executable hash against the registered hash. States: running, not_running, running_unverified (matching process name but image path cannot be queried), binary_changed, unknown/unavailable, or unsupported. This is a one-shot query, not background monitoring. It does not read foreground windows, titles, command lines, documents, or process memory and cannot start or stop anything. Access-denied process paths are reported as unverified, never as not running.


## 0.45.0 app allowlist lifecycle

The native tools expose the existing local registration/removal functions. Registration requires an explicit user request, a full local executable path and confirmed=true; it validates the binary and stores its hash without launching it. Unregister requires explicit confirmation and revokes pending launch requests, but does not stop running processes or delete files. Launch requests remain a separate action and still require local owner approval. Status is a separate on-demand read.


## 0.50.0
List aliases and pending counts without process enumeration; target a single registered alias for live status. After an application updates, explicitly confirm trust in the new executable to refresh the hash at the same path. This revokes pending launches for the old hash; no automatic refresh, launch, or permission escalation. A new launch still needs local approval.
