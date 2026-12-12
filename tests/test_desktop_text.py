import unittest
from unittest.mock import Mock,patch
from personal_core.desktop_text import set_focused_text,_write,SCRIPT

class DesktopTextTest(unittest.TestCase):
    def inv(self,**changes):
        return lambda:{"rows":[{"hwnd":"123","pid":45,"foreground":True,"minimized":False,"cloaked":False,**changes}]}
    def test_verified_literal(self):
        write=Mock(return_value={"status":"verified","verified":True,"attempted":True,"value":"untrusted"})
        r=set_focused_text("123",45,"Поиск","Rammstein Sonne",True,platform="win32",inventory=self.inv(),writer=write)
        self.assertTrue(r["verified"])
        self.assertFalse(r["submits"])
        self.assertNotIn("untrusted",str(r))
        write.assert_called_once_with({"hwnd":"123","pid":45,"name":"Поиск","text":"Rammstein Sonne"})
    def test_gates(self):
        write=Mock()
        self.assertEqual(set_focused_text("123",45,"Поиск","Song",platform="win32",writer=write)["status"],"explicit_request_required")
        self.assertEqual(set_focused_text("123",45,"Поиск","Song",True,platform="win32",inventory=self.inv(foreground=False),writer=write)["status"],"target_not_foreground")
        with self.assertRaises(ValueError):set_focused_text("123",45,"Поиск","x\ny",True,platform="win32",writer=write)
        write.assert_not_called()
        self.assertIn("IsPassword",SCRIPT)
        self.assertIn("SetValue",SCRIPT)
    def test_timeout_unknown(self):
        import subprocess
        with patch("personal_core.desktop_text.Path.is_file",return_value=True),patch("personal_core.desktop_text.subprocess.run",side_effect=subprocess.TimeoutExpired("helper",6)) as run:
            self.assertEqual(_write({"text":"test"})["status"],"outcome_unknown")
            self.assertFalse(run.call_args.kwargs["shell"])
