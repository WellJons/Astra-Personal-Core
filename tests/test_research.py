import unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.research import save_research,resume_research,research_plan,conversation_policy,validate,reactivate_research

class ResearchTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.k=Checkpoints(Store(Path(tmp.name)/"test.db"))
        self.k.register("research-demo","Example",confirmed=True)
        for name,fn in (("read_checkpoint",self.k.read),("save_checkpoint",self.k.save)):
            p=patch("personal_core.research."+name,fn);p.start();self.addCleanup(p.stop)
        self.data={"goal":"Compare docs","findings":"One source read","pending":"Check second source","sources":["https://example.org/docs"],"stop_reason":"timeout"}
    def test_resume(self):
        self.assertTrue(save_research("research-demo",0,json.dumps(self.data))["saved"])
        r=resume_research("research-demo")
        self.assertEqual(r["progress"],self.data)
        self.assertFalse(r["auto_retry"])
        self.assertEqual(save_research("research-demo",0,json.dumps(self.data))["status"],"revision_conflict")
    def test_reactivate_preserves_progress(self):
        save_research("research-demo",0,json.dumps(self.data))
        self.assertEqual(reactivate_research("research-demo",1)["status"],"explicit_request_required")
        result=reactivate_research("research-demo",1,confirmed=True)
        self.assertTrue(result["saved"])
        self.assertEqual(result["progress"],self.data|{"stop_reason":"in_progress"})
        self.assertFalse(result["network_called"])
        self.assertEqual(reactivate_research("research-demo",1,confirmed=True)["status"],"revision_conflict")
        self.assertEqual(reactivate_research("research-demo",2,confirmed=True)["status"],"already_active")
    def test_reactivate_blocker_and_complete(self):
        save_research("research-demo",0,json.dumps(self.data|{"stop_reason":"quota"}))
        self.assertEqual(reactivate_research("research-demo",1,confirmed=True)["status"],"blocker_not_resolved")
        self.assertTrue(reactivate_research("research-demo",1,confirmed=True,blocker_resolved=True)["saved"])
        save_research("research-demo",2,json.dumps(self.data|{"stop_reason":"complete","pending":""}))
        self.assertEqual(reactivate_research("research-demo",3,confirmed=True)["status"],"already_complete")
    def test_disable(self):
        self.k.set_enabled("research-demo",False,confirmed=True)
        self.assertEqual(resume_research("research-demo")["status"],"unavailable")
        self.assertFalse(save_research("research-demo",0,json.dumps(self.data))["saved"])
    def test_no_overwrite_normal(self):
        self.k.save("research-demo",0,"active","Normal project","Next")
        self.assertEqual(save_research("research-demo",1,json.dumps(self.data))["status"],"not_research_project")
    def test_invalid(self):
        for change in ({"sources":["file:///tmp/x"]},{"sources":["https://u:p@example.org"]},{"stop_reason":"complete"},{"pending":""}):
            with self.assertRaises(ValueError): validate(self.data|change)
    def test_situational_guidance(self):
        full=conversation_policy()
        for situation in ("chat","music","research","work","diagnostics"):
            result=conversation_policy(situation=situation)
            self.assertEqual(result["situation"],situation)
            self.assertLess(sum(map(len,result["rules"])),sum(map(len,full["rules"])))
            self.assertEqual(result["persona"],"preserve_native")
            self.assertFalse(result["automatic_context_injection"])
            self.assertTrue(any("approvals" in r for r in result["rules"]))
        chat=" ".join(conversation_policy(situation="chat")["rules"])
        music=" ".join(conversation_policy(situation="music")["rules"])
        self.assertNotIn("personal_diagnostic_context",chat)
        self.assertNotIn("personal_research_batch",chat)
        self.assertIn("personal_music_pick",music)
        self.assertNotIn("personal_ssh_batch_preview",music)
        self.assertIn("personal_research_recovery"," ".join(conversation_policy(situation="research")["rules"]))
        self.assertIn("personal_diagnostic_route"," ".join(conversation_policy(situation="diagnostics")["rules"]))
        with self.assertRaises(ValueError):conversation_policy(situation="other")

    def test_plan(self):
        self.assertFalse(research_plan("Example")["executes"])
        self.assertEqual(conversation_policy()["style"],"native")
        policy=conversation_policy({"language":"ru","commands":"single_line","initiative":"suggest","work_continuation":"same_turn"})
        self.assertTrue(policy["avoid_empty_signoff"])
        self.assertTrue(policy["continue_in_same_turn"])
        self.assertFalse(policy["host_deadline_control"])
        self.assertFalse(policy["automatic_context_injection"])
        self.assertTrue(any("one line" in item.lower() for item in policy["rules"]))
        self.assertTrue(any("personal_initiative_suggestions" in item for item in policy["rules"]))
        self.assertTrue(any("personal_ssh_batch_preview" in item for item in policy["rules"]))
        self.assertTrue(any("status-only reply" in item for item in policy["rules"]))
        self.assertTrue(any("casual chat" in item for item in policy["rules"]))
        self.assertTrue(any("provider quota" in item for item in policy["rules"]))
        self.assertTrue(any("personal_proactive_brief" in item for item in policy["rules"]))
        self.assertTrue(any("personal_preference_feedback" in item for item in policy["rules"]))
        self.assertTrue(any("same information" in item for item in policy["rules"]))
        self.assertTrue(any("casual chat" in item for item in policy["rules"]))

if __name__=="__main__": unittest.main()
