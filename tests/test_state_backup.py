import tempfile
import json
from personal_core.share import Handoffs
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
    def test_handoff_backup_does_not_restore_one_time_consent(self):
        source=Handoffs(Store(self.source/"handoffs.sqlite3"))
        item=source.draft("Disposable text")
        source.approve(item["id"],item["hash"],confirmed=True)
        result=backup_state(self.dest,source=self.source,confirmed=True)
        self.assertEqual(result["format"],2)
        self.assertEqual(result["files"],4)
        self.assertFalse(result["handoff_authorizations_copied"])
        copy=Handoffs(Store(self.dest/"handoffs.sqlite3"))
        self.assertEqual(copy.consume(item["id"])["status"],"unavailable")
        self.assertEqual(source.consume(item["id"])["status"],"ok")
    def test_legacy_manifest_still_verifies(self):
        backup_state(self.dest,source=self.source,confirmed=True)
        path=self.dest/"backup-manifest.json"
        data=json.loads(path.read_text(encoding="utf-8"))
        data["format"]=1
        data["missing"].remove("handoffs.sqlite3")
        path.write_text(json.dumps(data),encoding="utf-8")
        result=verify_state(self.dest)
        self.assertEqual(result["status"],"verified")
        self.assertEqual(result["not_in_backup_format"],["handoffs.sqlite3"])
    def test_failed_backup_cleanup(self):
        (self.source/"profile.json").write_text('{"unknown":"setting"}')
        with self.assertRaises(ValueError):backup_state(self.dest,source=self.source,confirmed=True)
        self.assertFalse(self.dest.exists())
        self.assertTrue((self.source/"core.sqlite3").is_file())
