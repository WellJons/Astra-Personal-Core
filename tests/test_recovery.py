import json,tempfile,unittest
from pathlib import Path
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.recovery import recovery_packet
from personal_core.research_journal import ResearchJournal

class RecoveryTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"state.db";self.cp=Checkpoints(Store(self.path))
        self.cp.register("demo","Разработка",confirmed=True)
    def reopen(self):return Checkpoints(Store(self.path))
    def save(self,rev=0,cp=None):
        return (cp or self.cp).save("demo",rev,"active","Milestone","Next",automatic=True)
    def test_autosave_persistent_and_revoked(self):
        self.assertEqual(self.save()["status"],"autosave_disabled")
        with self.assertRaises(PermissionError):self.cp.set_autosave("demo",True)
        self.cp.set_autosave("demo",True,confirmed=True)
        cp=self.reopen()
        self.assertTrue(self.save(cp=cp)["saved"])
        self.assertEqual(self.save(1,cp)["status"],"unchanged")
        self.assertEqual(self.save(0,cp)["status"],"revision_conflict")
        cp.set_enabled("demo",False,confirmed=True)
        cp.set_enabled("demo",True,confirmed=True)
        self.assertEqual(self.save(1,cp)["status"],"autosave_disabled")
    def test_pause_and_recreate(self):
        self.cp.set_autosave("demo",True,confirmed=True)
        self.cp.save("demo",0,"paused","Paused","Next")
        self.assertEqual(self.save(1)["status"],"explicit_save_required")
        self.cp.remove("demo",confirmed=True)
        self.cp.register("demo","New",confirmed=True)
        self.assertEqual(self.save()["status"],"autosave_disabled")
    def test_find_unicode(self):
        self.assertEqual(self.cp.find("РАЗРАБОТКА")["projects"][0]["alias"],"demo")
        self.cp.set_enabled("demo",False,confirmed=True)
        self.assertEqual(self.cp.find("demo")["projects"],[])
    def test_research_recovery(self):
        a="research-demo";self.cp.register(a,"Research",confirmed=True)
        progress={"goal":"Compare","findings":"","sources":[],"pending":"Find docs","stop_reason":"in_progress"}
        self.cp.save(a,0,"active",json.dumps({"kind":"research_v1",**progress}),"Find docs")
        j=ResearchJournal(self.cp)
        r=j.reserve(a,1,"first query");j.finish(a,r["request_id"],"complete",[{"title":"Docs"}])
        j.reserve(a,1,"second query")
        cp=self.reopen();packet=recovery_packet(cp,a)
        self.assertEqual(packet["query_counts"],{"complete":1,"pending":1})
        self.assertEqual(packet["progress"],progress)
        self.assertEqual(packet["resume_plan"]["completed_queries"],["first query"])
        self.assertEqual(packet["saved_results"][0]["results"],[{"title":"Docs"}])
        self.assertFalse(packet["more_completed_results"])
        self.assertEqual(packet["resume_plan"]["uncertain_queries"],["second query"])
        self.assertEqual(packet["resume_plan"]["next_action"],"read_saved_results_then_continue")
        self.assertFalse(packet["network_called"]);self.assertFalse(packet["auto_retry"])
        self.assertEqual(ResearchJournal(cp).page(a)["status"],"ok")
        cp.set_enabled(a,False,confirmed=True)
        self.assertEqual(recovery_packet(cp,a)["status"],"unavailable")
    def test_research_autosave_rejected(self):
        with self.assertRaises(ValueError):self.cp.save("research-demo",0,"active","Summary","Next",automatic=True)
