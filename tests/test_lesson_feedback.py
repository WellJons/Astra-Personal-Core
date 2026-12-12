import tempfile,unittest
from pathlib import Path
from personal_core.store import Store
from personal_core.knowledge import Knowledge
from personal_core.experience import Experience

class FeedbackTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"core.db";self.store=Store(self.path);self.k=Knowledge(self.store)
    def lesson(self,symptom="RTSP timeout",remedy="Check transport"):
        ident=self.k.draft("work",symptom,remedy,"Synthetic")["id"]
        Experience(self.store).review("work",ident,True,confirmed=True)
        digest=self.k.inspect("work",ident)["hash"]
        self.k.publish("work",ident,digest,confirmed=True)
        return ident,digest
    def vote(self,entry,outcome="helped",case="a"*32):
        return self.k.feedback("work",*entry,case,outcome)
    def test_persistence_and_idempotence(self):
        e=self.lesson()
        self.assertTrue(self.vote(e)["saved"])
        self.assertEqual(self.vote(e)["status"],"existing")
        self.assertEqual(self.vote(e,"failed")["status"],"case_conflict")
        reopened=Knowledge(Store(self.path))
        self.assertEqual(reopened.search("work","rtsp")["matches"][0]["outcomes"],{"helped":1,"failed":0,"not_applicable":0})
    def test_rank_and_relevance(self):
        a=self.lesson();b=self.lesson(remedy="Check socket")
        self.vote(a);self.vote(b,"failed")
        self.assertEqual(self.k.search("work","rtsp")["matches"][0]["id"],a[0])
        self.assertEqual(self.k.search("work","rtsp socket")["matches"][0]["id"],b[0])
    def test_outcome_signal(self):
        e=self.lesson();self.vote(e,"failed")
        self.assertEqual(self.k.search("work","таймаут")["matches"][0]["outcome_signal"],"failed_before")
        self.vote(e,"helped",case="b"*32)
        self.assertEqual(self.k.search("work","таймаут")["matches"][0]["outcome_signal"],"mixed_results")
    def test_changed_and_revoked(self):
        e=self.lesson();self.vote(e)
        with self.store.connect() as db:db.execute("UPDATE lessons SET remedy='New' WHERE id=?",(e[0],))
        self.assertFalse(self.vote(e,case="b"*32)["saved"])
        self.assertEqual(self.k.inspect("work",e[0])["outcomes"]["helped"],0)
        self.k.revoke("work",e[0])
        self.assertFalse(self.vote(e)["saved"])
    def test_not_applicable_and_reset(self):
        e=self.lesson();self.vote(e,"not_applicable")
        with self.assertRaises(PermissionError):self.k.clear_feedback("work",e[0])
        self.assertEqual(self.k.clear_feedback("work",e[0],confirmed=True),1)
        self.assertEqual(self.k.inspect("work",e[0])["outcomes"]["not_applicable"],0)
    def test_invalid_scope_and_case(self):
        e=self.lesson()
        with self.assertRaises(ValueError):self.vote(e,case="customer-name")
        with self.assertRaises(ValueError):self.k.feedback("personal",*e,"a"*32,"helped")
        self.assertFalse(self.k.feedback("development",*e,"a"*32,"helped")["saved"])
