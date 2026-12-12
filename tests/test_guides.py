import unittest
from personal_core.guides import guide,GUIDE_NAMES

class GuideTest(unittest.TestCase):
    def test_all_read_only(self):
        for topic in GUIDE_NAMES:
            g=guide(topic)
            self.assertFalse(g["executes"])
            self.assertFalse(g["actual_measurements"])
            self.assertTrue(g["checks"])
            self.assertTrue(g["evidence"])
    def test_isolated_copy(self):
        g=guide("rtsp"); g["checks"].clear()
        self.assertTrue(guide("rtsp")["checks"])
        with self.assertRaises(ValueError): guide("shell")

if __name__=="__main__": unittest.main()
