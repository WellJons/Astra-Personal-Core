import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin

class DesktopBatchWire(unittest.TestCase):
    def test_opt_in_and_dispatch(self):
        args={"hwnd":"123","pid":45,"steps_json":"[]"}
        with patch("personal_core.astra_plugin.run_batch",return_value={"status":"completed","steps":[]}) as run:
            with Harness(PersonalCorePlugin()) as h:
                self.assertEqual(h.call_tool("personal_desktop_batch",**args).json["status"],"disabled")
            with Harness(PersonalCorePlugin()).with_config({"desktop_windows_enabled":True,"desktop_batch_enabled":True}) as h:
                self.assertEqual(h.call_tool("personal_desktop_batch",**args).json["status"],"explicit_request_required")
                self.assertEqual(h.call_tool("personal_desktop_batch",**args,confirmed=True).json["status"],"completed")
            run.assert_called_once_with("123",45,"[]",True,allow_text=False)
