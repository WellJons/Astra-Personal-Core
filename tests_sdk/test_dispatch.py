import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin
from personal_core.profile import DEFAULTS

class DispatchTest(unittest.TestCase):
    def test_tools_and_dispatch(self):
        with patch("personal_core.astra_plugin.load",return_value=DEFAULTS), patch("personal_core.astra_plugin.public_preferences",return_value={"tone":"neutral"}), Harness(PersonalCorePlugin()) as h:
            self.assertEqual(set(h.tool_names()),{"personal_core_status","personal_preferences","personal_system_snapshot"})
            for name in h.tool_names():
                self.assertEqual(h.schema(name)["type"],"object")
            p=h.call_tool("personal_preferences")
            self.assertTrue(p.success)
            self.assertEqual(p.json["preferences"]["tone"],"neutral")
            d=h.call_tool("personal_system_snapshot")
            self.assertTrue(d.success)
            self.assertEqual(d.json["status"],"disabled")
            self.assertFalse(h.call_tool("personal_core_status").json["local_llm"])

if __name__=="__main__": unittest.main()
