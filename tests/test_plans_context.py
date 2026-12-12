import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from personal_core.store import Store
from personal_core.plans import Plans
from personal_core.context import select,preview,write_preview
from personal_core.experience import Experience

class Base(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.store=Store(self.root/"db.sqlite")
    def test_exact_plan_approval(self):
        p=Plans(self.store)
        r=p.create("work","local-health")
        with self.assertRaises(PermissionError): p.execute("work",r["id"],"wrong")
        with self.assertRaises(KeyError): p.execute("personal",r["id"],r["hash"])
        done=p.execute("work",r["id"],r["hash"])
        self.assertEqual(done["state"],"succeeded")
        self.assertEqual([x["state"] for x in done["steps"]],["succeeded","succeeded"])
        with self.assertRaises(RuntimeError): p.execute("work",r["id"],r["hash"])
    def test_partial_failure(self):
        p=Plans(self.store); r=p.create("work","local-health")
        def broken(): raise OSError("private detail")
        with patch.dict("personal_core.plans.TOOLS",{"system.info":broken}):
            done=p.execute("work",r["id"],r["hash"])
        self.assertEqual(done["state"],"partial_failure")
        self.assertEqual(done["steps"][0]["result"],{"error_type":"OSError"})
        self.assertEqual(done["steps"][1]["state"],"succeeded")
    def test_interruption_no_retry(self):
        p=Plans(self.store); r=p.create("work","local-health")
        def stop(): raise KeyboardInterrupt()
        with patch.dict("personal_core.plans.TOOLS",{"system.info":stop}):
            with self.assertRaises(KeyboardInterrupt): p.execute("work",r["id"],r["hash"])
        with self.assertRaises(PermissionError): p.mark_interrupted("work",r["id"])
        done=p.mark_interrupted("work",r["id"],worker_stopped=True)
        self.assertEqual([x["state"] for x in done["steps"]],["uncertain","skipped"])
        with self.assertRaises(RuntimeError): p.execute("work",r["id"],r["hash"])
    def test_catalog_change(self):
        p=Plans(self.store); r=p.create("work","local-health")
        with patch("personal_core.plans.CATALOG_VERSION",2):
            with self.assertRaises(PermissionError): p.execute("work",r["id"],r["hash"])
    def test_context_scope_and_review(self):
        m=self.store.remember("work","fact","example")
        other=self.store.remember("personal","fact","example")
        e=Experience(self.store); l=e.record("work","example","fix","test")
        self.assertEqual([x["id"] for x in select(self.store,"work","example")["memory"]],[m])
        with self.assertRaises(KeyError): preview(self.store,"work",[other],[],profile=self.root/"profile.json")
        with self.assertRaises(KeyError): preview(self.store,"work",[],[l],profile=self.root/"profile.json")
        e.review("work",l,True,confirmed=True)
        data=preview(self.store,"work",[m],[l],profile=self.root/"profile.json")
        self.assertEqual(data["verified_lessons"][0]["id"],l)
        self.assertTrue(data["local_only"])
        path=self.root/"context.json"
        self.assertFalse(write_preview(path,data)["shared_with_astra"])
        with self.assertRaises(FileExistsError): write_preview(path,data)
    def test_context_limits(self):
        with self.assertRaises(ValueError): preview(self.store,"work",list(range(1,12)),[])
        with self.assertRaises(ValueError): preview(self.store,"work",[1,1],[])

if __name__=="__main__": unittest.main()
