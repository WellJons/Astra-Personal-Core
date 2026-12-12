import tempfile
import unittest
from pathlib import Path
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.diagnostic_cases import manage_case,case_catalog
from personal_core.work_context import work_context

class DiagnosticCasesTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.cp=Checkpoints(Store(Path(tmp.name)/"test.db"))
        self.cp.register("demo","Archive",confirmed=True)
        self.cp.save("demo",0,"active","Investigating","Check input")
    def save(self,rev=0,obs='{"source":"pass"}',case="incident",topic="republish",confirmed=True):
        return manage_case(self.cp,"demo",case,"save",topic,obs,rev,confirmed)
    def test_merge_and_recovery(self):
        self.assertFalse(self.save(confirmed=False)["changed"])
        self.assertEqual(self.save()["revision"],1)
        result=self.save(1,'{"local_stream":"pass","republish":"fail"}')
        self.assertEqual(result["assessment"]["failed"],["republish"])
        self.assertEqual(result["observations"]["source"]["result"],"pass")
        self.assertIn("reported_at_utc",result["observations"]["source"])
        self.assertFalse(result["independently_measured"])
        self.assertEqual(self.save(1)["status"],"revision_conflict")
        self.assertEqual(work_context(self.cp,"demo")["diagnostic_cases"]["cases"][0]["case_id"],"incident")
        self.cp.save("demo",1,"blocked","Source passed","Check receiver")
        self.assertTrue(manage_case(self.cp,"demo","incident")["project_changed_since_save"])
    def test_isolation_and_remove(self):
        self.save()
        self.assertEqual(self.save(1,'{"tcp":"pass"}',topic="rtsp")["status"],"topic_conflict")
        self.save(case="second",obs='{"source":"fail"}')
        self.assertEqual(manage_case(self.cp,"demo","incident")["observations"]["source"]["result"],"pass")
        self.assertEqual(manage_case(self.cp,"demo","incident","remove",expected_revision=1)["status"],"explicit_request_required")
        self.assertTrue(manage_case(self.cp,"demo","incident","remove",expected_revision=1,confirmed=True)["changed"])
        self.assertEqual(len(case_catalog(self.cp,"demo")["cases"]),1)
        self.cp.set_enabled("demo",False,confirmed=True)
        self.assertEqual(case_catalog(self.cp,"demo")["cases"],[])
        self.assertEqual(manage_case(self.cp,"demo","second")["status"],"unavailable")
        self.cp.remove("demo",confirmed=True)
        self.cp.register("demo","New",confirmed=True)
        self.assertEqual(case_catalog(self.cp,"demo")["cases"],[])
    def test_invalid_and_limit(self):
        with self.assertRaises(ValueError):self.save(obs='{"source":true}')
        with self.assertRaises(ValueError):self.save(obs="{}")
        for i in range(12):self.save(case="case-"+str(i))
        self.assertEqual(self.save(case="extra")["status"],"case_limit")
