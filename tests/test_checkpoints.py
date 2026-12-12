import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store

class CheckpointsTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.k=Checkpoints(Store(Path(tmp.name)/"state.db"))
    def register(self):
        return self.k.register("demo","Example",confirmed=True)
    def save(self,revision=0):
        return self.k.save("demo",revision,"active","Tests passed","Review output","")
    def test_owner_opt_in(self):
        with self.assertRaises(PermissionError): self.k.register("demo","Example")
        self.assertFalse(self.save()["saved"])
        self.assertEqual(self.k.list_enabled(),[])
        self.register()
        self.assertEqual(self.k.read("demo")["checkpoint"]["revision"],0)
    def test_resume_and_conflict(self):
        self.register()
        self.assertEqual(self.save()["revision"],1)
        self.assertEqual(self.k.read("demo")["checkpoint"]["next_step"],"Review output")
        self.assertEqual(self.save()["status"],"revision_conflict")
        self.assertEqual(len(self.k.history_local("demo")),1)
    def test_concurrent_revision(self):
        self.register()
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda _:self.save(),range(2)))
        self.assertEqual(sum(r["saved"] for r in result),1)
    def test_revoke(self):
        self.register(); self.save()
        self.k.set_enabled("demo",False,confirmed=True)
        self.assertEqual(self.k.list_enabled(),[])
        self.assertEqual(self.k.read("demo")["status"],"unavailable")
        self.assertFalse(self.save(1)["saved"])
        self.assertEqual(len(self.k.history_local("demo")),1)
        self.k.set_enabled("demo",True,confirmed=True)
        self.assertTrue(self.save(1)["saved"])
    def test_history_limit(self):
        self.register()
        for i in range(25): self.save(i)
        self.assertEqual(len(self.k.history_local("demo")),20)
        self.assertEqual(self.k.history_local("demo")[-1]["revision"],6)
    def test_validate(self):
        self.register()
        for args in ((True,"active","a","b",""),(0,"unknown","a","b",""),(0,"active","a","",""),(0,"active","x"*1801,"b","")):
            with self.assertRaises(ValueError): self.k.save("demo",*args)
        with self.assertRaises(ValueError): self.k.register("../x","Invalid",confirmed=True)
    def test_remove(self):
        self.register(); self.save()
        with self.assertRaises(PermissionError): self.k.remove("demo")
        self.assertTrue(self.k.remove("demo",confirmed=True))
        self.assertEqual(self.k.history_local("demo"),[])

if __name__=="__main__": unittest.main()
