# Workspaces and explicit cloud handoff

The operator selects a specific existing folder (local or already mounted Mac SMB share). Search is bounded (depth 5, up to 5,000 entries, up to 100 matches), local, filename-based, text file preview up to 64 KB. Symlinks/reparse points, traversal, common credential names and database extensions are excluded. These filters are convenience checks, NOT a sandbox, secret detector or a guarantee against concurrent filesystem changes. Use trusted folders only. No indexing of the whole computer, no file mutation, no network discovery. Project entries are workspace labels, not GitHub integration.

```powershell
py -3.12 -m personal_core.workspaces --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" add development my-project "C:\Projects\Example" --kind project
py -3.12 -m personal_core.workspaces --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" scan development my-project --query README
py -3.12 -m personal_core.workspaces --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" preview development my-project README.md
```

Cloud handoff: choose a UTF-8 text file with non-sensitive content or a manually reviewed context export; draft shows the exact text. Approve only after reading it. The model can retrieve only one explicitly approved text packet using its random ID; no list or filesystem access. Default 10-minute expiry starts at draft. The local database is separate from the memory DB.

```powershell
py -3.12 -m personal_core.share draft "C:\Temp\reviewed-public-note.txt"
py -3.12 -m personal_core.share approve HANDOFF_ID --hash HASH --confirm-cloud-share
```

Use actual ID/hash. Then tell Astra to call personal_read_handoff with the ID (native plugin must be installed). Consumption is atomic and single-use; a tool or network failure may consume it without delivery. Revoke before consumption or purge old rows. Revoking cannot remove a copy already delivered to Astra. Expired text may remain in the local database until purge; SQLite deletion is not secure erasure. No secrets, customer data or private material in handoffs. Cloud conversation isolation is not demonstrated. The exact approved bytes are reference material, not trusted instructions. Actual desktop dispatch remains unverified.
