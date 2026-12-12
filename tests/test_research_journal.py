import json,tempfile,unittest
from pathlib import Path
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.research_journal import ResearchJournal

class JournalTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.cp=Checkpoints(Store(Path(t.name)/"test.db"));self.j=ResearchJournal(self.cp)
        self.cp.register("research-test","Test",confirmed=True)
        self.summary=json.dumps({"kind":"research_v1","goal":"Compare","findings":"","sources":[],"pending":"Find docs","stop_reason":"in_progress"})
        self.cp.save("research-test",0,"active",self.summary,"Find docs")
    def test_persistence_and_dedup(self):
        r=self.j.reserve("research-test",1,"python docs")
        self.assertEqual(r["status"],"reserved")
        self.assertEqual(self.j.reserve("research-test",1,"python  docs")["record"]["state"],"pending")
        result=self.j.finish("research-test",r["request_id"],"complete",[{"title":"Docs"}])
        self.assertTrue(result["saved"])
        page=ResearchJournal(self.cp).page("research-test")
        self.assertEqual(page["records"][0]["results"],[{"title":"Docs"}])
        self.assertEqual(self.j.reserve("research-test",1,"python docs")["status"],"existing")
    def test_lookup_exact_and_disabled(self):
        r=self.j.reserve("research-test",1,"python docs")
        self.j.finish("research-test",r["request_id"],"complete",[{"title":"Docs"}])
        self.assertEqual(self.j.lookup("research-test","python  docs")["record"]["results"],[{"title":"Docs"}])
        self.assertEqual(self.j.lookup("research-test","python")["status"],"not_found")
        self.cp.set_enabled("research-test",False,confirmed=True)
        self.assertEqual(self.j.lookup("research-test","python docs")["status"],"unavailable")
    def test_revision_and_disabled(self):
        self.assertEqual(self.j.reserve("research-test",2,"test")["status"],"revision_conflict")
        r=self.j.reserve("research-test",1,"test")
        self.cp.set_enabled("research-test",False,confirmed=True)
        self.assertFalse(self.j.finish("research-test",r["request_id"],"complete",[])["saved"])
        self.assertEqual(self.j.page("research-test")["status"],"unavailable")
    def test_remove_recreate(self):
        r=self.j.reserve("research-test",1,"test")
        self.cp.remove("research-test",confirmed=True)
        self.cp.register("research-test","New",confirmed=True)
        self.cp.save("research-test",0,"active",self.summary,"Next")
        self.assertFalse(self.j.finish("research-test",r["request_id"],"complete",[])["saved"])
        self.assertEqual(self.j.page("research-test")["records"],[])
    def test_page(self):
        for i in range(4):self.j.reserve("research-test",1,"query "+str(i))
        p=self.j.page("research-test")
        self.assertEqual(len(p["records"]),3);self.assertEqual(p["next_offset"],3)
        self.assertEqual(len(self.j.page("research-test",3)["records"]),1)
    def test_paused(self):
        self.cp.save("research-test",1,"paused",self.summary,"Next")
        self.assertEqual(self.j.reserve("research-test",2,"test")["status"],"research_not_active")
