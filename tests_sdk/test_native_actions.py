import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin
from personal_core.profile import DEFAULTS

class NativeActionsTest(unittest.TestCase):
    def test_native_config(self):
        with patch("personal_core.astra_plugin.public_preferences",return_value={"tone":"neutral"}), Harness(PersonalCorePlugin()).with_config({"native_profile":True,"tone":"friendly","commands":"single_line"}) as h:
            result=h.call_tool("personal_preferences").json
            self.assertNotIn("tone",result["preferences"])
            self.assertEqual(result["profile_source"],"astra_settings")
            self.assertEqual(result["persona"],"preserve_native")
            self.assertEqual(result["preferences"]["commands"],"single_line")
            self.assertNotIn("diagnostics",result["preferences"])
    def test_actions_registered(self):
        with patch("personal_core.astra_plugin.load",return_value=DEFAULTS), Harness(PersonalCorePlugin()) as h:
            actions={x.type:x for x in h.actions()}
            self.assertEqual(set(actions),{"diagnostic_preview_action","local_health_action","music_search_action","idle_status_action","initiative_hint_action","return_status_action","check_update_action","continuation_action","media_control_action"})
            self.assertFalse(actions["local_health_action"].ai_available)
            for name in ("music_search_action","idle_status_action","initiative_hint_action","return_status_action","check_update_action","continuation_action","media_control_action"):
                self.assertFalse(actions[name].ai_available)
            self.assertFalse(actions["diagnostic_preview_action"].ai_available)
            result=h.execute_action("diagnostic_preview_action",scenario="linux-health")
            self.assertFalse(result.result is None)
    def test_continuation_and_personal_defaults(self):
        with patch("personal_core.astra_plugin.public_preferences",return_value=DEFAULTS),patch("personal_core.astra_plugin.suggest_continuation",return_value={"status":"ok","candidates":[]}) as suggest,Harness(PersonalCorePlugin()).with_config({"native_profile":True,"language":"ru","detail":"balanced","commands":"single_line","initiative":"suggest","work_continuation":"same_turn","continuation_days":"30"}) as h:
            p=h.call_tool("personal_preferences").json
            self.assertEqual(p["preferences"]["commands"],"single_line")
            self.assertEqual(p["preferences"]["work_continuation"],"same_turn")
            h.call_tool("personal_continuation")
            suggest.assert_called_once_with(30)
    def test_no_diagnostics_consent_from_native_config(self):
        with patch("personal_core.astra_plugin.load",return_value=DEFAULTS),patch("personal_core.astra_plugin.snapshot") as snapshot,Harness(PersonalCorePlugin()).with_config({"native_profile":True,"diagnostics":"on"}) as h:
            self.assertEqual(h.call_tool("personal_system_snapshot").json["status"],"disabled")
            snapshot.assert_not_called()

if __name__=="__main__": unittest.main()
