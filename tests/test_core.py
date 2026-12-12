import json
import tempfile
import time
import unittest
from pathlib import Path
from personal_core.store import Store
from personal_core.tools import run
from personal_core.bridge import Bridge

class CoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.store=Store(self.root/"core.db")
    def test_scoped_memory(self):
        ident=self.store.remember("personal","preference","Привет")
        self.assertEqual(len(self.store.search("personal","ПРИВЕТ")),1)
        self.assertEqual(self.store.search("work","Привет"),[])
        self.assertFalse(self.store.forget("work",ident))
        self.assertTrue(self.store.forget("personal",ident))
    def test_transitions(self):
        ident=self.store.enqueue("work","system.info")
        with self.assertRaises(RuntimeError): self.store.transition("personal",ident,"queued","running")
        self.store.transition("work",ident,"queued","running")
        with self.assertRaises(RuntimeError): self.store.transition("work",ident,"queued","running")
        self.store.transition("work",ident,"running","uncertain")
        with self.assertRaises(ValueError): self.store.transition("work",ident,"uncertain","running")
        self.assertEqual(self.store.task("work",ident)["state"],"uncertain")
    def test_tools(self):
        with self.assertRaises(PermissionError): run(self.store,"work","shell")
        self.assertEqual(run(self.store,"work","system.info")["state"],"succeeded")
        self.assertGreater(run(self.store,"work","system.disk")["result"]["total_bytes"],0)
    def test_bridge_offline(self):
        b=Bridge(self.root)
        self.assertEqual(b.health()["status"],"offline")
        with self.assertRaises(PermissionError): b.probe()
        with self.assertRaises(RuntimeError): b.probe(True)
    def test_bridge_synthetic(self):
        (self.root/"ready.json").write_text(json.dumps({"status":"ready","pid":123,"time":time.time(),"version":"0.2.0"}))
        b=Bridge(self.root)
        self.assertEqual(b.health()["status"],"connected")
        self.assertFalse(b.health()["isolated_context"])
        ident=b.probe(True)["id"]
        self.assertEqual(b.result(ident)["state"],"inbox")
        (self.root/"outbox").mkdir()
        (self.root/"outbox"/(ident+".json")).write_text(json.dumps({"id":ident,"status":"success","text":"ASTRA_PERSONAL_CORE_OK"}))
        self.assertEqual(b.result(ident)["state"],"verified")
    def test_stale(self):
        (self.root/"ready.json").write_text(json.dumps({"status":"ready","pid":123,"time":time.time()-60}))
        self.assertEqual(Bridge(self.root).health()["status"],"stale")

if __name__=="__main__": unittest.main()
