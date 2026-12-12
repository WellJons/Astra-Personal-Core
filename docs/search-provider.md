# Native reserve search (0.21.0)

The native SDK web_search capability exposes Personal Core in Astra's AI → Web search provider/fallback settings. Minimum documented host version is 0.2.7. Use the existing provider first; select Personal Core as fallback if you want to use Brave. Enable the plugin's Brave setting and enter your own key in the password field. No key is required for the rest of Personal Core. Brave is a separate service and its plan can incur costs. Do not send sensitive queries to it or paste the API key into chat. Queries are transmitted to Brave only when the host invokes this selected provider. No key is returned by tools, stored by our code on disk, or logged; Astra owns configuration storage.

The adapter uses the fixed official Brave HTTPS endpoint with no redirects, one call, 8-second socket timeout and 11-second awaited response budget, bounded response size and up to ten results. A timed-out worker may continue unwinding; overlapping requests are refused until it finishes. No extra cache, retry, quota bypass, or custom provider chain. Astra chooses fallback and manages cache. Results are untrusted snippets, not verified claims. Missing key, 401/403, 402, 429 and general failure map to SDK refusal categories; not all provider plans express exhausted quota as 402. No publication dates invented. The host/model overall deadline is unchanged.

References:
- https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/web-search-plugins.md
- https://api-dashboard.search.brave.com/api-reference/web/search/get

CI uses synthetic responses and the SDK wire harness. A live API call and real Astra selection have not been tested; no paid account or token was provisioned. Existing research checkpoints still need an explicit save; the provider hook cannot automatically attribute a search to a project or intercept a whole dialogue.
