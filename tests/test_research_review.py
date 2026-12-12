import json,tempfile,unittest
from pathlib import Path
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.research_journal import ResearchJournal
from personal_core.research_review import source_review

class ReviewTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.cp=Checkpoints(Store(Path(t.name)/"test.db"));self.j=ResearchJournal(self.cp)
        self.a="research-demo";self.cp.register(self.a,"Docs",confirmed=True)
        self.cp.save(self.a,0,"active",json.dumps({"kind":"research_v1","goal":"Compare","findings":"","sources":[],"pending":"Find docs","stop_reason":"in_progress"}),"Next")
    def record(self,q,state,hits):
        r=self.j.reserve(self.a,1,q)
        self.j.finish(self.a,r["request_id"],state,hits)
    def test_group_and_filter(self):
        self.record("python docs","complete",[{"title":"Reference","url":"https://example.org/docs","snippet":"API examples"}])
        self.record("python version","complete",[{"title":"Reference","url":"https://example.org/docs","snippet":"Version history"},{"title":"Other","url":"https://example.org/other","snippet":"Other"}])
        self.record("blocked","quota",[])
        r=source_review(self.cp,self.a,"API version")
        self.assertEqual(r["unique_sources"],2)
        self.assertEqual(r["total_matches"],1)
        self.assertEqual(r["sources"][0]["query_count"],2)
        self.assertEqual(r["journal_slots_remaining"],27)
        self.assertEqual(r["refused_queries"][0]["retries_remaining"],2)
        self.assertFalse(r["network_called"])
        self.assertFalse(r["independently_verified"])
        self.cp.set_enabled(self.a,False,confirmed=True)
        self.assertEqual(source_review(self.cp,self.a)["sources"],[])
    def test_pagination_and_remove(self):
        for i in range(2):
            self.record("query "+str(i),"complete",[{"title":"Doc","url":"https://example.org/"+str(i*5+j),"snippet":"Text"} for j in range(5)])
        r=source_review(self.cp,self.a)
        self.assertEqual(len(r["sources"]),8);self.assertEqual(r["next_offset"],8)
        self.assertEqual(len(source_review(self.cp,self.a,offset=8)["sources"]),2)
        self.cp.remove(self.a,confirmed=True)
        self.assertEqual(source_review(self.cp,self.a)["status"],"unavailable")
