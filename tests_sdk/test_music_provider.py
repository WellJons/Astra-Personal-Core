import unittest

from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin


class FakeMedia:
    platform = "win32"

    def __init__(self):
        self.enabled = False
        self.preferred_app = ""
        self.control_calls = []

    def configure(self, enabled, preferred_app=""):
        self.enabled = enabled is True
        self.preferred_app = preferred_app if self.enabled else ""

    async def sessions(self):
        if not self.enabled:
            return {"status": "disabled", "sessions": []}
        return {
            "status": "ok",
            "sessions": [
                {
                    "app_id": "Spotify.exe",
                    "ambiguous_app_id": False,
                    "commands": ["play", "pause", "next", "seek", "shuffle", "repeat"],
                    "shuffle": True,
                    "repeat": "track",
                    "playback": "PLAYING",
                    "title": "Song",
                    "artist": "Artist",
                    "album": "Album",
                    "position_seconds": 30,
                    "duration_seconds": 180,
                },
                {
                    "app_id": "Duplicated.exe",
                    "ambiguous_app_id": True,
                    "commands": ["pause"],
                    "playback": "PAUSED",
                    "title": "Do not publish",
                    "artist": "",
                },
            ],
        }

    async def control(self, app_id, command, value="", expected=None):
        self.control_calls.append((app_id, command, value, expected))
        return {"status": "accepted", "accepted": True}


class MusicProviderTests(unittest.TestCase):
    def make_plugin(self):
        plugin = PersonalCorePlugin()
        plugin.media = FakeMedia()
        plugin.music_refresh_interval = 3600
        return plugin

    def test_publishes_only_unambiguous_windows_sessions(self):
        with Harness(self.make_plugin()).with_config({"media_fallback": True}) as h:
            snapshot = h.music_snapshot()
            self.assertEqual([x.service_id for x in snapshot.services], ["windows-media"])
            self.assertEqual(snapshot.services[0].status, "ready")
            self.assertFalse(snapshot.services[0].can_search)
            self.assertFalse(snapshot.services[0].can_play)
            self.assertEqual(len(snapshot.sessions), 1)
            session = snapshot.sessions[0]
            self.assertTrue(session.this_device)
            self.assertEqual(session.title, "Song")
            self.assertEqual(session.artist, "Artist")
            self.assertEqual(session.album, "Album")
            self.assertEqual(session.position_seconds, 30)
            self.assertEqual(session.duration_seconds, 180)
            self.assertEqual(list(session.controls), ["play", "pause", "next", "seek", "shuffle", "repeat"])
            self.assertTrue(session.shuffle)
            self.assertEqual(session.repeat,"track")
            self.assertTrue(session.session_key.startswith("win-"))

    def test_routes_control_to_exact_published_app(self):
        plugin = self.make_plugin()
        with Harness(plugin).with_config({"media_fallback": True}) as h:
            session = h.music_snapshot().sessions[0]
            result = h.music_control(session.session_key, "pause")
            self.assertEqual(result.error_code, "")
            self.assertEqual(plugin.media.control_calls[0][:3], ("Spotify.exe", "pause", ""))
            self.assertEqual(plugin.media.control_calls[0][3]["title"], "Song")
            result=h.music_control(session.session_key,"seek","60")
            self.assertEqual(result.error_code,"")
            self.assertEqual(plugin.media.control_calls[-1][:3],("Spotify.exe","seek","60"))
            self.assertEqual(plugin.media.control_calls[-1][3]["duration_seconds"],180)
            result=h.music_control(session.session_key,"like")
            self.assertEqual(result.error_code,"not_supported")
            self.assertEqual(len(plugin.media.control_calls),2)

    def test_disabled_setting_publishes_no_sessions(self):
        with Harness(self.make_plugin()).with_config({"media_fallback": False}) as h:
            snapshot = h.music_snapshot()
            self.assertEqual(snapshot.services[0].status, "disabled")
            self.assertEqual(len(snapshot.sessions), 0)

    def test_unknown_session_is_refused(self):
        with Harness(self.make_plugin()).with_config({"media_fallback": True}) as h:
            result = h.music_control("not-published", "pause")
            self.assertEqual(result.error_code, "not_found")

    def test_non_windows_platform_is_disabled(self):
        plugin = self.make_plugin()
        plugin.media.platform = "linux"
        with Harness(plugin).with_config({"media_fallback": True}) as h:
            snapshot = h.music_snapshot()
            self.assertEqual(snapshot.services[0].status, "disabled")
            self.assertEqual(len(snapshot.sessions), 0)


if __name__ == "__main__":
    unittest.main()
