import json
import unittest
from unittest.mock import Mock,patch
from personal_core.desktop_batch import parse_steps,run_batch,_execute

STEPS=[{"action":"invoke","kind":"Hyperlink","name":"Поиск"},{"action":"wait_for","kind":"Edit","name":"Search"},{"action":"set_text","kind":"Edit","name":"Search","text":"Rammstein Sonne"}]
class BatchTest(unittest.TestCase):
    def inv(self,**changes):
        return lambda:{"rows":[{"hwnd":"123","pid":45,"foreground":True,"visible_flag":True,"minimized":False,"cloaked":False,**changes}]}
    def test_complete(self):
        execute=Mock(return_value={"status":"completed","steps":[{"index":0,"action":"invoke","status":"invoked_unverified"},{"index":1,"action":"wait_for","status":"observed"},{"index":2,"action":"set_text","status":"verified","value":"not returned"}]})
        r=run_batch("123",45,json.dumps(STEPS),True,allow_text=True,platform="win32",inventory=self.inv(),executor=execute)
        self.assertEqual(r["completed_steps"],3)
        self.assertNotIn("not returned",str(r))
        execute.assert_called_once_with({"hwnd":"123","pid":45,"steps":STEPS})
    def test_gates_and_partial(self):
        execute=Mock(return_value={"status":"ambiguous_element","steps":[{"index":0,"action":"invoke","status":"invoked_unverified"}],"failed_index":1,"attempted_current":False})
        args=("123",45,json.dumps(STEPS))
        self.assertEqual(run_batch(*args,platform="win32",executor=execute)["status"],"explicit_request_required")
        self.assertEqual(run_batch(*args,True,platform="win32",executor=execute)["status"],"text_entry_disabled")
        self.assertEqual(run_batch(*args,True,allow_text=True,platform="win32",inventory=self.inv(foreground=False),executor=execute)["status"],"target_not_foreground")
        execute.assert_not_called()
        r=run_batch(*args,True,allow_text=True,platform="win32",inventory=self.inv(),executor=execute)
        self.assertEqual(r["completed_steps"],1);self.assertFalse(r["automatic_retry"])
        execute.assert_called_once()
    def test_validation(self):
        for v in ([],STEPS*4,[{"action":"shell","kind":"Edit","name":"test"}],[{"action":"invoke","kind":"Edit","name":"test"}],[{"action":"set_text","kind":"Edit","name":"test","text":"x\ny"}]):
            with self.assertRaises(ValueError):parse_steps(json.dumps(v))
    def test_scoped_steps_and_expected_value(self):
        steps=[{"action":"invoke","kind":"Button","name":"Play","parent_name":"Player","region":"bottom"},
               {"action":"expect_value","kind":"Edit","name":"Search","text":"Sonne"}]
        parsed=parse_steps(json.dumps(steps))
        self.assertEqual(parsed,steps)
        execute=Mock(return_value={"status":"completed","steps":[{"index":0,"action":"invoke","status":"invoked_unverified"},{"index":1,"action":"expect_value","status":"verified"}]})
        r=run_batch("123",45,json.dumps(steps),True,allow_text=True,platform="win32",inventory=self.inv(),executor=execute)
        self.assertTrue(r["final_condition_observed"])
        self.assertFalse(r["application_outcome_verified"])
        self.assertEqual(run_batch("123",45,json.dumps(steps),True,platform="win32",executor=execute)["status"],"text_entry_disabled")
        with self.assertRaises(ValueError):parse_steps(json.dumps([{**steps[0],"region":"left"}]))
        with self.assertRaises(ValueError):parse_steps(json.dumps([{**steps[0],"parent_name":42}]))
        execute.return_value={"status":"completed","steps":[{"index":0,"action":"invoke","status":"verified"}]}
        r=run_batch("123",45,json.dumps(steps),True,allow_text=True,platform="win32",inventory=self.inv(),executor=execute)
        self.assertEqual(r["status"],"outcome_unknown")
        self.assertEqual(r["completed_steps"],0)
    def test_timeout_unknown(self):
        import subprocess
        with patch("personal_core.desktop_batch.Path.is_file",return_value=True),patch("personal_core.desktop_batch.subprocess.run",side_effect=subprocess.TimeoutExpired("helper",12)) as run:
            self.assertEqual(_execute({"steps":STEPS})["status"],"outcome_unknown")
            self.assertFalse(run.call_args.kwargs["shell"])
