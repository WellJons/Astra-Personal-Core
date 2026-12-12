# Resumable research and natural conversation

Official SDK documentation: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/web-search-plugins.md . A single provider call has a maximum 30-second deadline, possibly lower due to host/model settings. The exact cause of the user's "time is up" message remains unverified. A manually imported plugin cannot send chat messages as the user; no DOM or client permission is requested. Do not bypass quotas, deadlines, or normal authorization.

Register a dedicated, non-sensitive alias using the existing local project panel, or:
```powershell
py -3.12 -m personal_core.checkpoints register research-demo "Research" --confirm
```
Ask Astra explicitly to save research checkpoints for that project. Tools plan stages, save a compact structured checkpoint (1800 characters total), and resume it by alias. Store only already consulted public links and actual findings, not secrets or customer data. URL syntax validation does not establish that a source is public or was consulted. The model supplies observations; no independent source verification. State is persisted before timeout only if the model calls the checkpoint tool in time. Native project history retains 20 revisions. Any chat with the plugin can access enabled projects. Resume requires user request; no automatic retries, external requests or continuation of a terminated chat.

The two-query batch is sequential: each result is journaled before the next provider call. If a provider preflight refusal occurs before reservation (disabled, busy, auth refusal, cooldown or inactive project), the current query remains in the returned pending suffix; no network call is claimed. If a query already has a pending, uncertain, quota or auth record, it is not replayed automatically. Batch responses include network_called and queries_attempted so the model can distinguish provider use from cached results and preflight refusals.

The preferences tool returns natural dialogue guidance: avoid empty sign-offs, ask useful follow-up questions where appropriate, respect a completed task and a stop request. It cannot change Astra's system prompt or force the model to continue a turn. Native character and voice unchanged. Native web-search provider/fallback settings may help when the actual problem is a provider failure; no provider installed here.
