import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin

class DesktopTextWire(unittest.TestCase):
    def test_gates_and_dispatch(self):
        args={"hwnd":"123","pid":45,"field_name":"Search","text":"Sonne"}
        with patch("personal_core.astra_plugin.set_focused_text",return_value={"status":"verified","verified":True}) as write:
            with Harness(PersonalCorePlugin()) as h:
                self.assertEqual(h.call_tool("personal_desktop_text",**args).json["status"],"disabled")
            with Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True,"desktop_text_enabled":True}) as h:
                self.assertEqual(h.call_tool("personal_desktop_text",**args).json["status"],"explicit_request_required")
                self.assertTrue(h.call_tool("personal_desktop_text",**args,confirmed=True).json["verified"])
            write.assert_called_once_with("123",45,"Search","Sonne",True)
    def test_optional_reader(self):
        with patch("personal_core.astra_plugin.inspect_controls",return_value={"status":"ok","controls":[]}) as inspect,Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True,"desktop_winapp_enabled":True}) as h:
            self.assertEqual(h.call_tool("personal_desktop_controls",hwnd="123",pid=45).json["status"],"ok")
            self.assertTrue(callable(inspect.call_args.kwargs["reader"]))
