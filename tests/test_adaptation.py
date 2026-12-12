import tempfile
import unittest
from pathlib import Path
from personal_core.adaptation import change_preference, read_overrides, effective_preferences

class AdaptationTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"adaptation.sqlite3"

    def test_read_does_not_create_database(self):
        self.assertEqual(read_overrides(self.path), {})
        self.assertFalse(self.path.exists())
        self.assertFalse(change_preference("all","reset",confirmed=True,path=self.path)["changed"])
        self.assertFalse(self.path.exists())

    def test_explicit_and_persistent(self):
        with self.assertRaises(PermissionError):
            change_preference("detail","concise",path=self.path)
        self.assertFalse(self.path.exists())
        self.assertTrue(change_preference("detail","concise",confirmed=True,path=self.path)["changed"])
        self.assertFalse(change_preference("detail","concise",confirmed=True,path=self.path)["changed"])
        effective,overrides,status=effective_preferences({"detail":"balanced","commands":"single_line","tone":"friendly"},self.path)
        self.assertEqual(effective,{"detail":"concise","commands":"single_line"})
        self.assertEqual(overrides,{"detail":"concise"})
        self.assertEqual(status,"ok")
        change_preference("detail","reset",confirmed=True,path=self.path)
        self.assertEqual(effective_preferences({"detail":"balanced"},self.path)[0],{"detail":"balanced"})

    def test_only_enumerated_values(self):
        for key,value in (("tone","neutral"),("diagnostics","on"),("detail","arbitrary message"),("all","concise")):
            with self.assertRaises(ValueError):
                change_preference(key,value,confirmed=True,path=self.path)
        self.assertFalse(self.path.exists())
        for key,value in (("detail","concise"),("language","ru")):
            change_preference(key,value,confirmed=True,path=self.path)
        change_preference("all","reset",confirmed=True,path=self.path)
        self.assertEqual(read_overrides(self.path),{})

    def test_corrupt_storage_falls_back(self):
        self.path.write_text("not sqlite",encoding="utf-8")
        self.assertEqual(effective_preferences({"detail":"balanced"},self.path),({"detail":"balanced"},{},"unavailable"))

if __name__=="__main__":
    unittest.main()
