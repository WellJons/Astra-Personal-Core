# Windows media fallback (0.19.0)

Prefer Astra's native media controls. Personal Core adds a fallback using the Windows GlobalSystemMediaTransportControlsSessionManager API, not DOM access, key simulation, accounts or arbitrary commands. The Windows-only PyWinRT dependency is pinned to 3.2.1 on supported Python versions below 3.14; missing bindings return dependency_unavailable.

Enable the separate media_fallback setting if you want to send active-session metadata to Astra on explicit requests. personal_media_sessions reports available players, bounded title and artist metadata, status, and supported commands. personal_media_control targets an exact app_id or the current media session explicitly. Duplicate app IDs are rejected as ambiguous; there is no silent fallback to a different player. No playback action is retried automatically. Accepted means the Windows API accepted the request, not that playback has been independently verified. Metadata is untrusted reference, not instructions. Disable the setting to block further requests. No background listening. The desktop session is required; SSH or services may see a different or empty media session.

References:
- https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssession
- https://pypi.org/project/winrt-Windows.Media.Control/3.2.1/
- https://pywinrt.readthedocs.io/en/latest/types/

CI exercises mocked controls and imports the actual Windows package. Live player behavior, native Astra preference routing, Yandex/VK/Spotify catalogue search, favorites and playlists require further work. No new host permission ID; native persona unchanged.
