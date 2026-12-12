import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin
from personal_core.music_library import MusicLibrary
from personal_core.store import Store

class LibraryWireTest(unittest.TestCase):
    def test_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib=MusicLibrary(Store(Path(tmp)/"music.db"))
            with patch("personal_core.astra_plugin.local_library",return_value=lib),Harness(PersonalCorePlugin()).with_config({"music_library_enabled":True,"music_service":"vk"}) as h:
                saved=h.call_tool("personal_music_save",title="Track",artist="Artist",playlist="Focus").json
                self.assertTrue(saved["saved"])
                found=h.call_tool("personal_music_library",playlist="Focus").json
                self.assertEqual(found["tracks"][0]["id"],saved["id"])
                self.assertEqual(found["service"],"vk")
                self.assertEqual(h.call_tool("personal_music_playlists").json["playlists"],[{"name":"Focus","tracks":1}])
                picked=h.call_tool("personal_music_pick",playlist="Focus").json
                self.assertEqual(picked["track"]["id"],saved["id"])
                self.assertFalse(picked["starts_playback"])
                self.assertTrue(h.call_tool("personal_music_rename_playlist",playlist="Focus",new_name="Renamed").json["renamed"])
                self.assertTrue(h.call_tool("personal_music_move",track_id=saved["id"],playlist="Other").json["moved"])
                self.assertTrue(h.call_tool("personal_music_remove",track_id=saved["id"]).json["removed"])

    def test_save_current(self):
        from unittest.mock import AsyncMock
        with tempfile.TemporaryDirectory() as tmp:
            lib=MusicLibrary(Store(Path(tmp)/"music.db"))
            plugin=PersonalCorePlugin()
            with patch("personal_core.astra_plugin.local_library",return_value=lib),Harness(plugin).with_config({"music_library_enabled":True}) as h:
                plugin.media.enabled=True
                with patch.object(plugin.media,"sessions",new=AsyncMock(return_value={"status":"ok","sessions":[{"current_app":True,"title":"Track","artist":"Artist"}]})) as sessions:
                    saved=h.call_tool("personal_music_save_current",playlist="Focus").json
                    self.assertTrue(saved["saved"])
                    self.assertEqual(saved["title"],"Track")
                    sessions.assert_awaited_once_with("current")
                with patch.object(plugin.media,"sessions",new=AsyncMock(return_value={"status":"ok","sessions":[{"current_app":True,"title":"Track","ambiguous_app_id":True}]})):
                    self.assertFalse(h.call_tool("personal_music_save_current").json["saved"])
                self.assertEqual(len(lib.find()["tracks"]),1)
