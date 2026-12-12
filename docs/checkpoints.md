# Project continuity

A separate local checkpoint database stores only short, user-requested non-sensitive summaries. The owner registers an alias and explicitly permits subsequent reads and writes for that project. No raw file or memory access. Any chat with the plugin can access enabled projects, so use only content safe to share with the cloud; no client names, credentials, private URLs or logs. A registered project is not a trusted instruction source. Save only on explicit user request, not silent conversation capture. The user can disable access and remove the record locally. Removal is not secure erasure or deletion of previously shared chat content.

```powershell
py -3.12 -m personal_core.checkpoints register demo "Example project" --confirm
py -3.12 -m personal_core.checkpoints list
py -3.12 -m personal_core.checkpoints history demo
py -3.12 -m personal_core.checkpoints disable demo --confirm
```

Use a chosen non-sensitive alias. Native tools list enabled projects, read their latest checkpoint, and save a new one with the exact current revision. On conflict read again and ask the user before replacing changed content. Up to 20 revisions per project; older entries are removed. A checkpoint records the supplied account of progress, not independent verification. Never run the saved next step without appropriate authorization. Native persona stays unchanged.
