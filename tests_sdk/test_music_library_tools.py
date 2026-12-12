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
                self.assertTrue(h.call_tool("personal_music_remove",track_id=saved["id"]).json["removed"])
