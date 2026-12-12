import tempfile
import unittest
from pathlib import Path
from personal_core.state_backup import backup_state,verify_state
from personal_core.store import Store
from personal_core.profile import save,DEFAULTS

class StateBackupTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.source=self.root/"state";self.source.mkdir()
        self.dest=self.root/"copy"
        Store(self.source/"core.sqlite3").remember("work","test","saved")
        Store(self.source/"checkpoints.sqlite3")
        save(self.source/"profile.json",DEFAULTS|{"detail":"detailed"})
    def test_backup_verify_and_no_overwrite(self):
        with self.assertRaises(PermissionError):backup_state(self.dest,source=self.source)
        result=backup_state(self.dest,source=self.source,confirmed=True)
        self.assertEqual(result["files"],3)
        self.assertFalse(result["host_settings_included"])
        self.assertIn("music.sqlite3",result["missing"])
        self.assertEqual(verify_state(self.dest)["status"],"verified")
        self.assertEqual(Store(self.dest/"core.sqlite3").search("work","saved")[0]["body"],"saved")
        with self.assertRaises(FileExistsError):backup_state(self.dest,source=self.source,confirmed=True)
        (self.dest/"profile.json").write_text("{}")
        with self.assertRaises(ValueError):verify_state(self.dest)
    def test_failed_backup_cleanup(self):
        (self.source/"profile.json").write_text('{"unknown":"setting"}')
        with self.assertRaises(ValueError):backup_state(self.dest,source=self.source,confirmed=True)
        self.assertFalse(self.dest.exists())
        self.assertTrue((self.source/"core.sqlite3").is_file())
