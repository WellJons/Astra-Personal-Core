import unittest
from personal_core.companion import ReturnDetector

def sample(seconds):
    return {"status":"ok","idle_seconds":seconds}

class ReturnTest(unittest.TestCase):
    def test_return_once(self):
        d=ReturnDetector()
        self.assertFalse(d.observe(sample(1000),15,now=0)["returned"])
        self.assertTrue(d.observe(sample(2),15,now=60)["returned"])
        self.assertFalse(d.observe(sample(1),15,now=70)["returned"])
    def test_no_stale_or_changed(self):
        d=ReturnDetector()
        d.observe(sample(1000),15,now=0)
        self.assertFalse(d.observe(sample(0),15,now=121)["returned"])
        d.observe(sample(1000),15,now=130)
        self.assertFalse(d.observe(sample(0),5,now=140)["returned"])
    def test_unavailable_resets(self):
        d=ReturnDetector(); d.observe(sample(1000),15,now=0)
        self.assertFalse(d.observe({"status":"unsupported"},15,now=1)["returned"])
        self.assertFalse(d.observe(sample(0),15,now=2)["returned"])
    def test_cooldown(self):
        d=ReturnDetector(); d.observe(sample(400),5,now=0)
        self.assertTrue(d.observe(sample(0),5,now=1)["returned"])
        d.observe(sample(400),5,now=60)
        self.assertFalse(d.observe(sample(0),5,now=61)["returned"])

if __name__=="__main__": unittest.main()
