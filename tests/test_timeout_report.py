import json,tempfile,unittest
from pathlib import Path
from personal_core.timeout_report import classify,MAX_BYTES
class ReportTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)/"test.log"
    def test_counts_only(self):
        self.p.write_text("web_search deadline exceeded TOKEN=private-test\nmodel HTTP 429\nconnection reset\n",encoding="utf-8")
        r=classify(self.p)
        self.assertEqual(r["indicators"]["deadline"],1)
        self.assertEqual(r["same_line_search_or_model_context"]["rate_limit"],1)
        self.assertFalse(r["root_cause_confirmed"])
        self.assertNotIn("private-test",json.dumps(r))
        self.assertNotIn(str(self.p),json.dumps(r))
    def test_tail(self):
        self.p.write_bytes(b"timeout\n"+b"a"*(MAX_BYTES+10)+b"\nweb_search HTTP 429\n")
        r=classify(self.p)
        self.assertTrue(r["tail_only"])
        self.assertEqual(r["indicators"]["deadline"],0)
        self.assertEqual(r["indicators"]["rate_limit"],1)
    def test_binary(self):
        self.p.write_bytes(b"\x00\x00")
        with self.assertRaises(ValueError):classify(self.p)
