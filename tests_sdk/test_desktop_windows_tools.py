import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin

class DesktopWindowsWireTest(unittest.TestCase):
    def test_enabled_and_music_handoff(self):
        with patch("personal_core.astra_plugin.window_inventory",return_value={"status":"ok","windows":[{"hwnd":"1","title":"Яндекс Музыка"}]}) as scan,Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True}) as h:
            r=h.call_tool("personal_desktop_windows",query="editor",offset=20,include_hidden=True).json
            self.assertEqual(r["status"],"ok")
            scan.assert_called_once_with("editor",20,True)
            scan.reset_mock()
            r=h.call_tool("personal_music_play_request",title="Sonne",artist="Rammstein",service="yandex").json
            self.assertEqual(r["desktop_candidates"]["windows"][0]["hwnd"],"1")
            self.assertFalse(r["starts_playback"])
            scan.assert_called_once_with("яндекс музыка",0,False)
            scan.reset_mock()
            r=h.call_tool("personal_music_play_request",title="Sonne",service="yandex",destination="browser").json
            self.assertNotIn("desktop_candidates",r)
            scan.assert_not_called()
            self.assertTrue(h.call_tool("personal_core_status").json["desktop_windows_enabled"])
