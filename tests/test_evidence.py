import unittest
from personal_core.evidence import assess,parse,schema,STAGES

class EvidenceTest(unittest.TestCase):
    def test_empty_is_unknown(self):
        for topic in STAGES:
            r=assess(topic,{})
            self.assertEqual(r["status"],"incomplete")
            self.assertEqual(len(r["missing"]),len(STAGES[topic]))
            self.assertFalse(r["root_cause_confirmed"])
            self.assertFalse(r["independently_measured"])
    def test_republish(self):
        r=assess("republish",{"source":"pass","local_stream":"pass","transport":"pass","republish":"fail"})
        self.assertEqual(r["failed"],["republish"])
        self.assertEqual(r["missing"],["receiver"])
        self.assertEqual(r["status"],"reported_failure")
        self.assertFalse(r["executes"])
    def test_conflict(self):
        r=assess("rtsp",{"tcp":"fail","playback":"pass"})
        self.assertEqual(r["consistency_review"][0]["later_pass"],"playback")
        self.assertFalse(r["root_cause_confirmed"])
    def test_smtp_login_not_delivery(self):
        r=assess("smtp",{"dns":"pass","tcp":"pass","tls":"pass","auth":"pass"})
        self.assertEqual(r["status"],"incomplete")
        self.assertEqual(r["missing"],["acceptance","delivery"])
    def test_optional(self):
        r=assess("smtp",{"dns":"pass","tcp":"pass","tls":"pass","auth":"pass","acceptance":"not_applicable","delivery":"not_applicable"})
        self.assertEqual(r["status"],"reported_checks_passed")
        self.assertFalse(r["root_cause_confirmed"])
        with self.assertRaises(ValueError): assess("smtp",{"tcp":"not_applicable"})
    def test_bad_values(self):
        for data in ([],{"tcp":True},{"secret":"pass"},{"tcp":"yes"},{"tcp":[]}):
            with self.assertRaises(ValueError): assess("smtp",data)
        with self.assertRaises(ValueError): parse('{"tcp":"pass","tcp":"fail"}')
        with self.assertRaises(ValueError): parse("x"*4097)
    def test_schema(self):
        self.assertEqual(schema("rtsp")["observations"][0]["id"],"tcp")
        self.assertFalse(schema("rtsp")["executes"])
        with self.assertRaises(ValueError): schema("unknown")

if __name__=="__main__": unittest.main()
