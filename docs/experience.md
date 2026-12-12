# Troubleshooting library

A local library of symptom, remedy and evidence. Notes start as drafts; only the operator can mark them verified. Search is scope-bound and case-insensitive, verified only by default. Verification is the operator's judgment, not a claim that the software independently checked the remote fix. No automatic replay, generation or cloud export.

```powershell
py -3.12 -m personal_core.experience --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" record work "Timeout" "Check routing" "Connectivity restored in test"
py -3.12 -m personal_core.experience --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" find work "Timeout" --include-drafts
py -3.12 -m personal_core.experience --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" review work 1 accept --confirm
```

Use the actual ID from record, not necessarily 1. Do not store passwords, tokens or customer information. Keep the database outside Git. Notes are inert text, never executable instructions.
