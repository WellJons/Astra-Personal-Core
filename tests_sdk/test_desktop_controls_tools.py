import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin

class ControlsWireTest(unittest.TestCase):
    def test_gating_and_dispatch(self):
        with patch("personal_core.astra_plugin.inspect_controls",return_value={"status":"ok","controls":[]}) as inspect:
            with Harness(PersonalCorePlugin()) as h:
                self.assertEqual(h.call_tool("personal_desktop_controls",hwnd="123",pid=45).json["status"],"disabled")
            inspect.assert_not_called()
            with Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True}) as h:
                r=h.call_tool("personal_desktop_controls",hwnd="123",pid=45,query="search",kind="Edit").json
                self.assertEqual(r["status"],"ok")
                inspect.assert_called_once_with("123",45,"search","Edit",False)

    def test_combined_inspection(self):
        with patch("personal_core.astra_plugin.inspect_application",return_value={"status":"ok","controls":[]}) as inspect,Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True}) as h:
            self.assertEqual(h.call_tool("personal_desktop_inspect",app_query="music",control_query="search",kind="Edit").json["status"],"ok")
            inspect.assert_called_once_with("music","search","Edit")
