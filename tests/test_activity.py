import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from personal_core.activity import change_activity,read_activity

class ActivityTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"activity.db"
        self.now=datetime(2026,12,12,10,tzinfo=timezone.utc)

    def test_explicit_and_expiry(self):
        self.assertEqual(read_activity(self.path,now=self.now)["status"],"inactive")
        self.assertFalse(self.path.exists())
        with self.assertRaises(PermissionError):
            change_activity("start","work",120,path=self.path,now=self.now)
        r=change_activity("start","work",120,confirmed=True,path=self.path,now=self.now)
        self.assertEqual(r["remaining_minutes"],120)
        self.assertEqual(read_activity(self.path,now=self.now+timedelta(minutes=1))["mode"],"work")
        self.assertEqual(read_activity(self.path,now=self.now+timedelta(minutes=120))["status"],"inactive")
        self.assertFalse(r["changes_notifications"])

    def test_switch_clear_invalid(self):
        for mode,minutes in (("other",60),("work",0),("work",721),("work",True)):
            with self.assertRaises(ValueError):
                change_activity("start",mode,minutes,confirmed=True,path=self.path,now=self.now)
        for mode in ("gaming","rest"):
            change_activity("start",mode,60,confirmed=True,path=self.path,now=self.now)
        self.assertEqual(read_activity(self.path,now=self.now)["mode"],"rest")
        self.assertTrue(change_activity("clear",confirmed=True,path=self.path,now=self.now)["changed"])
        self.assertIsNone(read_activity(self.path,now=self.now)["mode"])

    def test_bad_store(self):
        self.path.write_text("invalid",encoding="utf-8")
        self.assertEqual(read_activity(self.path,now=self.now)["status"],"unavailable")
