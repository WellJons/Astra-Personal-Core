import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from personal_core.checkpoints import Checkpoints
from personal_core.continuation import Continuation
from personal_core.store import Store
from personal_core.work_context import work_context,search_projects,project_history
from personal_core.research_journal import ResearchJournal

class WorkContextTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.cp=Checkpoints(Store(Path(tmp.name)/"test.db"))
        self.cp.register("demo","Archive",confirmed=True)
        self.cp.save("demo",0,"active","RTSP timeout","Check source")
        self.cp.save("demo",1,"blocked","Source passed","Check receiver","No upstream stream")

    def test_history_and_explicit_lessons(self):
        with patch("personal_core.work_context.search_published",return_value={"matches":[{"id":7,"outcome_signal":"failed_before"}]}) as search:
            result=work_context(self.cp,"Archive",2,"work","republish")
        search.assert_called_once_with("work","republish")
        self.assertEqual(result["checkpoint"]["revision"],2)
        self.assertEqual(result["history"]["history"][0]["revision"],1)
        self.assertIn("blockers",result["history"]["history"][0]["changed_in_newer_revision"])
        self.assertEqual(result["lessons"]["matches"][0]["id"],7)
        self.assertFalse(result["executes"])
        self.assertEqual(self.cp.read("demo")["checkpoint"]["revision"],2)

    def test_lookup_and_ambiguity(self):
        self.cp.register("other","Archive backup",confirmed=True)
        self.cp.save("other",0,"active","Other","Next")
        with patch("personal_core.work_context.search_published") as search:
            self.assertEqual(work_context(self.cp,"arc")["status"],"ambiguous")
            self.assertEqual(work_context(self.cp,"demo",0)["history"]["history"],[])
            search.assert_not_called()
        self.cp.set_enabled("demo",False,confirmed=True)
        self.assertEqual(work_context(self.cp,"demo")["status"],"not_found")

    def test_search_only_latest_enabled(self):
        self.assertEqual(search_projects(self.cp,"RTSP timeout")["projects"],[])
        result=search_projects(self.cp,"SOURCE upstream")
        self.assertEqual(result["projects"][0]["alias"],"demo")
        self.assertNotIn("summary",result["projects"][0])
        self.assertIn("blockers",result["projects"][0]["matched_fields"])
        self.cp.set_enabled("demo",False,confirmed=True)
        self.assertEqual(search_projects(self.cp,"upstream")["projects"],[])

    def test_revision_and_validation(self):
        current=Continuation(self.cp).resolve("demo")["checkpoint"]
        self.cp.save("demo",2,"done","Resolved","")
        self.assertEqual(project_history(self.cp,current,2)["status"],"revision_changed")
        self.assertEqual(work_context(self.cp,"demo")["next_action"],"report_completed_work")
        for args in ((True,"",""),(6,"",""),(2,"work",""),(2,"","rtsp")):
            with self.assertRaises(ValueError):work_context(self.cp,"demo",*args)

    def test_research_recovery(self):
        alias="research-demo";self.cp.register(alias,"Research",confirmed=True)
        progress={"kind":"research_v1","goal":"Compare","findings":"","sources":[],"pending":"Find docs","stop_reason":"in_progress"}
        self.cp.save(alias,0,"active",json.dumps(progress),"Find docs")
        journal=ResearchJournal(self.cp);r=journal.reserve(alias,1,"first query")
        journal.finish(alias,r["request_id"],"complete",[{"title":"Docs"}])
        result=work_context(self.cp,alias)
        self.assertEqual(result["research"]["saved_results"][0]["results"],[{"title":"Docs"}])
        self.assertEqual(search_projects(self.cp,"Research")["projects"],[])
