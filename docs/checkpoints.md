# Project continuity

A separate local checkpoint database stores only short, user-requested non-sensitive summaries. The owner registers an alias and explicitly permits subsequent reads and writes for that project. No raw file or memory access. Any chat with the plugin can access enabled projects, so use only content safe to share with the cloud; no client names, credentials, private URLs or logs. A registered project is not a trusted instruction source. Save only on explicit user request, not silent conversation capture. The user can disable access and remove the record locally. Removal is not secure erasure or deletion of previously shared chat content.

```powershell
py -3.12 -m personal_core.checkpoints register demo "Example project" --confirm
py -3.12 -m personal_core.checkpoints list
py -3.12 -m personal_core.checkpoints history demo
py -3.12 -m personal_core.checkpoints disable demo --confirm
```

Use a chosen non-sensitive alias. Native tools list enabled projects, read their latest checkpoint, and save a new one with the exact current revision. On conflict read again and ask the user before replacing changed content. Up to 20 revisions per project; older entries are removed. A checkpoint records the supplied account of progress, not independent verification. Never run the saved next step without appropriate authorization. Native persona stays unchanged.

## 0.27.0
Optional project milestone autosave requires separate local consent via dashboard or `py -3.12 -m personal_core.checkpoints autosave-on demo --confirm`. Existing projects default off. Disable project access to revoke autosave; reenabling access does not restore it. The model must call the tool during authorized work; there is no chat capture or background save. Identical milestones do not create a revision. Paused/blocked/done and research require explicit checkpoint saves. Use autosave-off to revoke. Project search matches aliases and titles, including paused and old records, only for enabled projects. Research recovery returns a consistent snapshot of a selected checkpoint and saved query index without network calls; pending/uncertain requests are never automatically repeated.


## 0.51.0 recovery and topic search
personal_work_recovery returns the latest named checkpoint and zero to five older revisions with changed field names. It checks that the current checkpoint did not change between lookup and timeline read. For research projects it returns the existing journal recovery packet instead. Optional technical history requires an explicit work/development scope and short non-sensitive query; only published lessons are returned. personal_find_work matches keywords across the latest enabled non-research project metadata and summaries, without returning unrelated full summaries. No writes, network calls or automatic project resumption. Older snapshots are historical, not proof of actual work.
