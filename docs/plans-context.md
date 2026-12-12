# Plans and context selection

A plan is a frozen catalog entry. Creation returns an ID, exact plan hash and preview. The operator runs the exact approved plan once. Only local read-only functions are supported. No SSH, arbitrary shell, mutation, credential access, or native Astra confirmation override. Results are stored in the local database. A crash leaves running state; after verifying the worker is stopped the operator can mark the plan uncertain without replay. Catalog version changes invalidate prior approval. Hashes detect mismatches, not tampering by a local administrator.

```powershell
py -3.12 -m personal_core.plans --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" create work local-health
py -3.12 -m personal_core.plans --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" inspect work PLAN_ID
py -3.12 -m personal_core.plans --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" execute work PLAN_ID --approve-hash PLAN_HASH
```

Replace PLAN_ID and PLAN_HASH from creation. Do not retry an interrupted execution. After stopping the worker, use interrupted work PLAN_ID --worker-stopped. No background scheduling yet.

Context selection searches one profile and verified lessons. Preview accepts exact IDs selected by the operator. Nothing goes to the model automatically. Review any data before manually sharing with Astra; avoid customer data, secrets, and sensitive content, and consider its shared conversation context. No automatic redaction is claimed.

```powershell
py -3.12 -m personal_core.context --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" select work "timeout"
py -3.12 -m personal_core.context --db "$env:LOCALAPPDATA\AstraPersonalCore\core.sqlite3" preview work --memory 1 --lesson 2
```

IDs are examples. Optional --out writes a new local file; never commit it. The current native plugin does not read context packets.
