import tempfile
import unittest
from pathlib import Path
from personal_core.store import Store
from personal_core.maintenance import backup,interrupted,mark_uncertain

class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.store=Store(self.root/"source.db")
    def test_backup(self):
        self.store.remember("personal","test","example")
        dest=self.root/"backup.db"
        self.assertEqual(backup(self.store.path,dest)["status"],"verified")
        self.assertEqual(len(Store(dest).search("personal","example")),1)
        with self.assertRaises(FileExistsError): backup(self.store.path,dest)
        with self.assertRaises(FileExistsError): backup(self.store.path,self.store.path)
    def test_reconcile(self):
        ident=self.store.enqueue("work","system.info")
        self.store.transition("work",ident,"queued","running")
        self.assertEqual(interrupted(self.store,"personal"),[])
        self.assertEqual(interrupted(self.store,"work")[0]["id"],ident)
        with self.assertRaises(PermissionError): mark_uncertain(self.store,"work",ident)
        self.assertEqual(mark_uncertain(self.store,"work",ident,True)["state"],"uncertain")
        with self.assertRaises(RuntimeError): mark_uncertain(self.store,"work",ident,True)

if __name__=="__main__": unittest.main()
