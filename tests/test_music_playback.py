import unittest
from personal_core.music_playback import playback_request,verify_playback

class PlaybackTest(unittest.TestCase):
    def test_prepare(self):
        p=playback_request("yandex","Song & #","Artist")
        self.assertEqual(p["query"],"Artist Song & #")
        self.assertTrue(p["host_actions_required"])
        self.assertFalse(p["starts_playback"])
        self.assertFalse(p["service_verified"])
        self.assertTrue(p["url"].startswith("https://music.yandex.ru/search?"))
        self.assertEqual(playback_request("spotify","x"*140,"y"*90)["query"],"x"*140)
        for args in (("x","Song",""),("vk","",""),("vk","a\n","")):
            with self.assertRaises(ValueError):playback_request(*args)
    def test_desktop_destination(self):
        p=playback_request("yandex","Song","Artist")
        self.assertEqual(p["destination"],"desktop")
        self.assertEqual(p["desktop_app_id_hint"],"ru.yandex.desktop.music")
        self.assertFalse(p["browser_fallback_allowed"])
        self.assertTrue(playback_request("yandex","Song",destination="browser")["browser_fallback_allowed"])
        with self.assertRaises(ValueError):playback_request("yandex","Song",destination="other")
    def test_verify(self):
        row={"app_id":"Browser","title":"Song","artist":"Artist","playback":"PLAYING"}
        def check(**updates):
            return verify_playback({"status":"ok","sessions":[row|updates]},"song","artist")
        self.assertTrue(check()["playback_verified"])
        self.assertFalse(check()["service_verified"])
        self.assertEqual(check(title="Other")["status"],"track_mismatch")
        self.assertEqual(check(artist="")["status"],"artist_unavailable")
        self.assertEqual(check(artist="Other")["status"],"artist_mismatch")
        self.assertEqual(check(playback="PAUSED")["status"],"matching_track_not_playing")
        self.assertFalse(check(ambiguous_app_id=True)["playback_verified"])
        title_only=verify_playback({"status":"ok","sessions":[row]},"Song")
        self.assertEqual(title_only["status"],"matching_title_playing")
        self.assertFalse(title_only["playback_verified"])
        self.assertEqual(verify_playback({"status":"disabled"},"Song")["status"],"disabled")
