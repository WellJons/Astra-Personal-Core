import unittest
from unittest.mock import patch,Mock
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin

class ScenarioWire(unittest.TestCase):
    def test_opt_in_and_preview(self):
        store=Mock()
        store.catalog.return_value={"status":"ok","scenarios":[]}
        store.prepare.return_value={"status":"preview","executes":False}
        store.save.return_value={"status":"saved"}
        with patch("personal_core.astra_plugin.local_scenarios",return_value=store) as local:
            with Harness(PersonalCorePlugin()) as h:
                self.assertEqual(h.call_tool("personal_desktop_scenario_list").json["status"],"disabled")
            local.assert_not_called()
            with Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True,"desktop_scenarios_enabled":True}) as h:
                self.assertEqual(h.call_tool("personal_desktop_scenario_list",query="music").json["status"],"ok")
                self.assertFalse(h.call_tool("personal_desktop_scenario_prepare",alias="demo",input_text="Song").json["executes"])
                args={"alias":"demo","title":"Demo","exe":"demo.exe","steps_json":"[]"}
                self.assertEqual(h.call_tool("personal_desktop_scenario_save",**args).json["status"],"explicit_request_required")
                self.assertEqual(h.call_tool("personal_desktop_scenario_save",**args,confirmed=True).json["status"],"saved")
            store.catalog.assert_called_once_with("music")
            store.prepare.assert_called_once_with("demo","Song")
            store.save.assert_called_once_with("demo","Demo","demo.exe","[]",0,True)
