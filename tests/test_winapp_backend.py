import unittest
from unittest.mock import patch,Mock
from personal_core.winapp_backend import project,read

class WinAppTest(unittest.TestCase):
    def req(self):return {"hwnd":"123","kinds":["Edit"],"terms":["поиск"],"include_offscreen":False}
    def test_projection_and_scope(self):
        e={"type":"Edit","name":"Поиск","selector":"txt-search-1234","isOffscreen":False,"isEnabled":True,"isEditable":True,"value":"SECRET","x":-20,"y":0,"width":100,"height":18}
        r=project({"windows":[{"hwnd":123,"elements":[{"type":"Pane","name":"Main","children":[e,{**e,"isPassword":True}]}]},{"hwnd":124,"elements":[e]}]},self.req())
        self.assertEqual(len(r["controls"]),1)
        self.assertEqual(r["controls"][0]["bounds"]["left"],-20)
        self.assertNotIn("SECRET",str(r))
        self.assertEqual(r["controls"][0]["selector"],"txt-search-1234")
        self.assertEqual(project({"elements":[]},self.req())["status"],"backend_incompatible")
    def test_fixed_command(self):
        with patch("personal_core.winapp_backend.shutil.which",return_value="winapp.exe"),patch("personal_core.winapp_backend.subprocess.run",return_value=Mock(returncode=0,stdout=b'{"windows":[{"hwnd":123,"elements":[]}]}')) as run:
            read(self.req())
            self.assertEqual(run.call_args.args[0],["winapp.exe","ui","inspect","-w","123","--interactive","--depth","10","--json"])
            self.assertFalse(run.call_args.kwargs["shell"])
    def test_missing(self):
        with patch("personal_core.winapp_backend.shutil.which",return_value=None):self.assertEqual(read(self.req())["status"],"backend_missing")
