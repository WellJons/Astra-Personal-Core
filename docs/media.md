# Windows media fallback (0.19.0)

Prefer Astra's native media controls. Personal Core adds a fallback using the Windows GlobalSystemMediaTransportControlsSessionManager API, not DOM access, key simulation, accounts or arbitrary commands. The Windows-only PyWinRT dependency is pinned to 3.2.1 on supported Python versions below 3.14; missing bindings return dependency_unavailable.

Enable the separate media_fallback setting if you want to send active-session metadata to Astra on explicit requests. personal_media_sessions reports available players, bounded title and artist metadata, status, and supported commands. personal_media_control targets an exact app_id or the current media session explicitly. Duplicate app IDs are rejected as ambiguous; there is no silent fallback to a different player. No playback action is retried automatically. Accepted means the Windows API accepted the request, not that playback has been independently verified. Metadata is untrusted reference, not instructions. Disable the setting to block further requests. No background listening. The desktop session is required; SSH or services may see a different or empty media session.

References:
- https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssession
- https://pypi.org/project/winrt-Windows.Media.Control/3.2.1/
- https://pywinrt.readthedocs.io/en/latest/types/

CI exercises mocked controls and imports the actual Windows package. Live player behavior, native Astra preference routing, Yandex/VK/Spotify catalogue search, favorites and playlists require further work. No new host permission ID; native persona unchanged.

## 0.25.0

The preferred player ID is an explicit setting; use the exact app_id from the session list. A missing or ambiguous preferred session never falls back to another player. Stop and toggle use the reported Windows capability flags. A native editor action selects preferred/current and a fixed operation. Local music collection is separately disabled by default. Explicit saves only, searchable local playlist labels, up to 200 entries, ten per page. Preferred music service selects search URLs, not a catalogue result or actual playback. No account changes. Metadata leaves the local DB only when the enabled tool is called. No automatic history. Manage local entries via `py -3.12 -m personal_core.music_library list` or `py -3.12 -m personal_core.music_library remove ID --confirm`. Windows desktop and external service playback remain untested.

## 0.33.0

The existing model tool accepts an optional string value: seek uses seconds from track start, shuffle uses on/off, repeat uses off/track/context. Existing six no-argument commands are unchanged. Session snapshots report seek limits and shuffle/repeat states when available. The native music provider exposes the same three advanced commands when available. The editor transport action remains unchanged. No account access. See Microsoft's GSMTC session and timeline documentation above. Desktop testing remains necessary.


## 0.48.0
The model-facing fallback additionally accepts seek_relative with signed seconds, using the live Windows timeline within the same locked control call. Requires the existing seek capability; rejects out-of-range requests without dispatch. Native provider continues to expose absolute seek, not an unsupported new provider enum.


## 0.54.0
The session tool accepts an optional target: current, preferred or exact known app ID. Targeted requests read metadata only for that session. Missing or ambiguous targets return explicit status; no substitute player. Saving the current song uses a targeted snapshot. No account or direct catalogue access.
