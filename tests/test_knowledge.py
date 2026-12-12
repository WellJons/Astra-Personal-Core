import tempfile
import unittest
from pathlib import Path
from personal_core.store import Store
from personal_core.experience import Experience
from personal_core.knowledge import Knowledge

class KnowledgeTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.store=Store(Path(tmp.name)/"core.db"); self.k=Knowledge(self.store)
    def draft(self,scope="work"):
        return self.k.draft(scope,"RTSP timeout","Check transport","Synthetic example")["id"]
    def verified(self):
        i=self.draft(); Experience(self.store).review("work",i,True,confirmed=True)
        return i,self.k.inspect("work",i)["hash"]
    def test_draft_dedup(self):
        i=self.draft()
        self.assertEqual(self.draft(),i)
        self.assertEqual(len(self.k.list_local("work")),1)
        self.assertEqual(self.k.search("work","RTSP")["matches"],[])
    def test_review_and_share(self):
        i=self.draft(); h=self.k.inspect("work",i)["hash"]
        with self.assertRaises(PermissionError): self.k.publish("work",i,h,confirmed=True)
        Experience(self.store).review("work",i,True,confirmed=True)
        self.assertEqual(self.k.search("work","RTSP")["matches"],[])
        with self.assertRaises(PermissionError): self.k.publish("work",i,h)
        with self.assertRaises(PermissionError): self.k.publish("work",i,"wrong",confirmed=True)
        self.k.publish("work",i,h,confirmed=True)
        self.assertEqual(self.k.search("work","rtsp transport")["matches"][0]["id"],i)
        self.assertEqual(self.k.search("development","RTSP")["matches"],[])
        self.assertTrue(self.k.revoke("work",i))
        self.assertEqual(self.k.search("work","RTSP")["matches"],[])
    def test_changed_content_not_shared(self):
        i,h=self.verified(); self.k.publish("work",i,h,confirmed=True)
        with self.store.connect() as db:
            db.execute("UPDATE lessons SET remedy='Changed' WHERE id=?",(i,))
        self.assertFalse(self.k.inspect("work",i)["published"])
        self.assertEqual(self.k.search("work","RTSP")["matches"],[])
    def test_no_personal_scope(self):
        for scope in ("personal","gaming"):
            with self.assertRaises(ValueError): self.draft(scope)
            with self.assertRaises(ValueError): self.k.search(scope,"RTSP")
    def test_bilingual_concepts_and_scope(self):
        i,h=self.verified();self.k.publish("work",i,h,confirmed=True)
        r=self.k.search("work","как устранить таймаут РТСП")
        self.assertEqual(r["matches"][0]["id"],i)
        self.assertEqual(r["matches"][0]["match_terms"],2)
        self.assertEqual(r["matches"][0]["exact_match_terms"],0)
        self.assertEqual(self.k.search("development","таймаут")["matches"],[])
        with self.assertRaises(ValueError):self.k.search("work","как и на")
    def test_validation(self):
        with self.assertRaises(ValueError): self.k.draft("work","x"*1201,"fix","test")
        with self.assertRaises(ValueError): self.k.search("work","")
        with self.assertRaises(ValueError): self.k.draft("work","x\x00","fix","test")

if __name__=="__main__": unittest.main()
