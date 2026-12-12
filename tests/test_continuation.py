import json,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from personal_core.checkpoints import Checkpoints
from personal_core.continuation import Continuation,stamp
from personal_core.store import Store

class ContinuationTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.k=Checkpoints(Store(Path(t.name)/"test.db"));self.c=Continuation(self.k)
        self.now=datetime(2026,12,12,10,tzinfo=timezone.utc)
    def add(self,alias,state="active",reason=None,days=0):
        self.k.register(alias,alias,confirmed=True)
        summary="Completed preliminary work"
        if reason is not None:
            summary=json.dumps({"kind":"research_v1","goal":"Compare","findings":"One source","pending":"" if reason=="complete" else "Read next source","sources":[],"stop_reason":reason})
        r=self.k.save(alias,0,state,summary,"" if state=="done" else "Next")
        with self.k.store.connect() as db:db.execute("UPDATE checkpoint_history SET created_at=? WHERE alias=?",(stamp(self.now-timedelta(days=days)),alias))
        return r["revision"]
    def aliases(self,now=None,days=14):return [r["alias"] for r in self.c.suggest(now or self.now,days)["candidates"]]
    def test_filter(self):
        for alias,state,reason,days in (("active-one","active",None,0),("done-one","done",None,0),("paused-one","paused",None,0),("old-one","active",None,15),("blocked-one","blocked",None,0),("research-timeout","blocked","timeout",0),("research-quota","blocked","quota",0),("research-paused","paused","user_pause",0),("research-bad","active",None,0)):
            self.add(alias,state,reason,days)
        self.assertEqual(self.aliases(),["active-one","research-timeout"])
        self.assertEqual(self.aliases(days=90),["active-one","research-timeout","old-one"])
        self.k.set_enabled("active-one",False,confirmed=True)
        self.assertEqual(self.aliases(),["research-timeout"])
    def test_checkpoint_context_and_horizon(self):
        self.add("active-one",days=60)
        item=self.c.suggest(self.now)["candidates"][0]
        self.assertEqual(item["summary"],"Completed preliminary work")
        self.assertEqual(item["blockers"],"")
        self.assertEqual(item["next_step"],"Next")
        self.assertEqual(self.c.suggest(self.now)["lookback_days"],90)
        with self.assertRaises(ValueError):self.c.suggest(self.now,45)
    def test_research_context(self):
        self.add("research-demo","blocked","timeout")
        item=self.c.suggest(self.now)["candidates"][0]
        self.assertEqual(item["goal"],"Compare")
        self.assertEqual(item["findings"],"One source")
        self.assertEqual(item["sources"],[])
        self.assertEqual(item["next_step"],"Read next source")
        self.assertEqual(item["resume_tool"],"personal_research_recovery")
    def test_snooze_persistent(self):
        rev=self.add("demo")
        self.assertTrue(self.c.feedback("demo",rev,"snooze_24h",self.now)["saved"])
        self.assertEqual(Continuation(self.k).suggest(self.now)["candidates"],[])
        self.assertEqual(self.aliases(self.now+timedelta(hours=24)),["demo"])
    def test_dismiss_restore_revision(self):
        rev=self.add("demo")
        self.c.feedback("demo",rev,"dismiss",self.now)
        self.assertEqual(self.aliases(),[])
        self.c.feedback("demo",rev,"restore",self.now)
        self.assertEqual(self.aliases(),["demo"])
        self.c.feedback("demo",rev,"dismiss",self.now)
        self.k.save("demo",rev,"active","New state","Next")
        with self.k.store.connect() as db:db.execute("UPDATE checkpoint_history SET created_at=? WHERE alias='demo'",(stamp(self.now),))
        self.assertEqual(self.aliases(),["demo"])
        self.assertEqual(self.c.feedback("demo",rev,"dismiss",self.now)["status"],"revision_conflict")
    def test_remove_recreate(self):
        rev=self.add("demo");self.c.feedback("demo",rev,"dismiss",self.now)
        self.k.remove("demo",confirmed=True)
        self.add("demo")
        self.assertEqual(self.aliases(),["demo"])
    def test_limit_order(self):
        for n in range(5):self.add("demo-"+str(n),days=n)
        self.assertEqual(self.aliases(),["demo-0","demo-1","demo-2"])
    def test_named_target(self):
        rev=self.add("old-project",days=170)
        self.c.feedback("old-project",rev,"dismiss",self.now)
        self.add("new-project")
        r=self.c.resolve("OLD-PROJECT")
        self.assertEqual(r["checkpoint"]["alias"],"old-project")
        self.assertEqual(r["checkpoint"]["autosave"],0)
        self.assertFalse(r["auto_resume"])
        self.assertEqual(self.c.resolve("project")["status"],"ambiguous")
        self.k.set_enabled("old-project",False,confirmed=True)
        self.assertEqual(self.c.resolve("old-project")["status"],"not_found")
        self.add("paused-one","paused")
        self.add("done-one","done")
        self.add("research-quota","blocked","quota")
        self.assertEqual(self.c.resolve("paused-one")["next_action"],"resume_only_on_explicit_request")
        self.assertEqual(self.c.resolve("done-one")["next_action"],"report_completed_work")
        result=self.c.resolve("research-quota")
        self.assertEqual(result["resume_tool"],"personal_research_recovery")
        self.assertEqual(result["checkpoint"]["progress"]["stop_reason"],"quota")
    def test_invalid_feedback(self):
        self.add("demo")
        for rev,decision in ((True,"dismiss"),(1,"unknown")):
            with self.assertRaises(ValueError):self.c.feedback("demo",rev,decision,self.now)
        self.k.set_enabled("demo",False,confirmed=True)
        self.assertFalse(self.c.feedback("demo",1,"dismiss",self.now)["saved"])
