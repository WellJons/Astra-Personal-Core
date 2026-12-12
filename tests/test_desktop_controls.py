import unittest
from unittest.mock import Mock,patch
from personal_core.desktop_controls import inspect_controls,inspect_application,_read,SCRIPT

class ControlsTest(unittest.TestCase):
    def inventory(self,**changes):
        return lambda:{"rows":[{"hwnd":"123","pid":45,"visible_flag":True,"minimized":False,"cloaked":False,**changes}]}
    def test_scope_and_filter(self):
        reader=Mock(return_value={"status":"ok","controls":[{"name":"Поиск","kind":"Edit"}]})
        r=inspect_controls("123",45,"ПОИСК","Edit",platform="win32",reader=reader,inventory=self.inventory())
        self.assertEqual(r["controls"][0]["kind"],"Edit")
        reader.assert_called_once_with({"hwnd":"123","pid":45,"terms":["поиск"],"kinds":["Edit"],"include_offscreen":False})
        self.assertFalse(r["executes"])
    def test_stale_minimized_and_invalid(self):
        reader=Mock()
        self.assertEqual(inspect_controls("123",46,platform="win32",reader=reader,inventory=self.inventory())["status"],"stale_window")
        self.assertEqual(inspect_controls("123",45,platform="win32",reader=reader,inventory=self.inventory(minimized=True))["status"],"window_not_ready")
        with self.assertRaises(ValueError):inspect_controls("123;cmd",45,platform="win32")
        reader.assert_not_called()
    def test_empty_provider_explicit_native_fallback(self):
        r=inspect_controls("123",45,platform="win32",reader=Mock(return_value={"status":"ok","controls":[],"visited":3}),inventory=self.inventory())
        self.assertTrue(r["native_fallback_recommended"])
        self.assertFalse(r["repeat_same_scan"])
        self.assertIn("RawViewWalker",SCRIPT)
    def test_combined_inspection(self):
        row={"hwnd":"123","pid":45,"title":"Music","exe":"music.exe","foreground":True,"visible_flag":True,"minimized":False,"cloaked":False}
        packet={"rows":[row],"partial":False,"limited":False,"failed_windows":0}
        inv=Mock(return_value=packet)
        reader=Mock(return_value={"status":"ok","controls":[{"name":"Search"}]})
        r=inspect_application("music","search",platform="win32",inventory=inv,reader=reader)
        self.assertEqual(r["window"]["hwnd"],"123")
        self.assertEqual(r["controls"][0]["name"],"Search")
        inv.assert_called_once_with()
        row["minimized"]=True;reader.reset_mock()
        self.assertEqual(inspect_application("music",platform="win32",inventory=inv,reader=reader)["status"],"window_not_ready")
        reader.assert_not_called()
        packet["rows"].append({**row,"hwnd":"124"})
        self.assertEqual(inspect_application("music",platform="win32",inventory=inv,reader=reader)["status"],"choose_window")
        reader.assert_not_called()
    def test_timeout(self):
        import subprocess
        with patch("personal_core.desktop_controls.Path.is_file",return_value=True),patch("personal_core.desktop_controls.subprocess.run",side_effect=subprocess.TimeoutExpired("helper",6)) as run:
            self.assertEqual(_read({"terms":["'; arbitrary"]})["status"],"provider_timeout")
            self.assertFalse(run.call_args.kwargs["shell"])
            self.assertIn(b"arbitrary",run.call_args.kwargs["input"])
