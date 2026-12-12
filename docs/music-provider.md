# Windows media provider (0.32.0)

Personal Core declares Astra's official music_provider capability and reports Windows Global System Media Transport Controls (GSMTC) sessions to the native Astra music hub.

## What appears in Astra

When Media fallback is enabled, the provider polls the current Windows media sessions every 10 seconds and publishes the latest whole snapshot:

- track title, artist and album when Windows exposes them;
- playback state and current position/duration when available;
- the app identity and a safe, stable session key;
- only the transport controls Windows reports as available: play, pause, next and previous.

Astra can route those controls to the exact app session that was published. Ambiguous duplicate app IDs are omitted rather than risking control of the wrong player. Before a provider command is dispatched, the plugin rechecks the live title, artist, album and available duration against the published snapshot. If the track has changed, it refuses the stale command and refreshes the snapshot rather than seeking or toggling the new track.

## Boundaries

- The existing Media fallback setting is the only opt-in. It is off by default.
- No new host permission IDs are added. The provider uses the existing local Windows media-session bridge.
- It does not sign in to Yandex Music, VK or Spotify; no cookies, tokens, browser scraping or DOM access.
- Catalogue search, queue retrieval and direct track playback are not implemented. Service-specific search links remain a separate explicit-request feature.
- This provider requires Astra and the plugin to be running on Windows. It is not an OS-level background service; if Astra is closed, no live polling or control is available.
- On non-Windows platforms the provider reports itself disabled and publishes no sessions.

This is a native media-session bridge, not full parity with a service-specific Music Controller plugin.

## 0.33.0

The provider now exposes seek, shuffle and repeat only when the exact Windows session supports them. Seek uses seconds from track start (including nonzero Windows start timestamps) and is constrained by the live seek interval. Native actions are checked against the last published session before dispatch; the Windows controller rechecks capability and exact target. On configuration changes, older asynchronous snapshots cannot republish disabled sessions. No streaming login or additional permission.


## 0.41.0 local collection

With local music library enabled, list playlist names/counts and move a selected saved ID to a named local playlist. A duplicate destination leaves both rows intact. With both library and media fallback enabled, an explicit save-current-song request reads one current Windows media snapshot and saves its title/artist, refusing ambiguous or missing metadata. No automatic listening history, external catalogue, direct playback, or streaming playlist changes.


## 0.48.0 local collection
Search supports terms across artist/title/playlist, with exact and phrase matches ranked ahead of newer entries. Random selection includes all matching entries (up to the collection limit), optionally excluding a selected ID. Rename preserves track IDs and refuses collisions with another playlist. All actions remain local; no account changes, catalogue verification or playback from a search URL.


## 0.55.0 native-first playback
Use Astra's native direct music tools where available. Otherwise personal_music_play_request prepares a supported service search URL plus exact expected metadata from a requested title/artist or saved track ID. The host can use its existing authorized browser/app tools to inspect results and start the requested track. The plugin does not itself call those tools. personal_music_verify reads one selected GSMTC session; title+artist and PLAYING indicate matching reported playback, not audible sound or verification of a browser's service. Title-only matches are weaker. No automatic clicking, login, payment or retry. Native browser capability, service search routes and actual playback require desktop acceptance.


## 1.0.1
Desktop is the default destination for personal_music_play_request. Use native app discovery/launch and accessibility controls first. Browser is an explicit alternative only. A missing media session is not proof that the app is closed. Reported timeline durations below one second or positions beyond duration are treated as unreliable, and seeking is refused. No guessed duration, new dependencies or automatic coordinate clicks. Native desktop invocation still requires actual host testing.
