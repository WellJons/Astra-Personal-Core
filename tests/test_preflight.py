import tempfile
import unittest
from pathlib import Path
from personal_core.preflight import manifest_check,report
from personal_core import __version__

class PreflightTest(unittest.TestCase):
    def test_project_manifest(self):
        root=Path(__file__).resolve().parent.parent
        self.assertTrue(manifest_check(root/"plugin.toml"))
        self.assertFalse(report(root)["host_registration_verified"])
    def test_reject_permission(self):
        root=Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plugin.toml"
            p.write_text((root/"plugin.toml").read_text(encoding="utf-8").replace("[permissions]","[permissions]\nclient = { reason = \"test\" }"),encoding="utf-8")
            self.assertFalse(manifest_check(p))
    def test_reject_stale_version_or_capability(self):
        root=Path(__file__).resolve().parent.parent
        source=(root/"plugin.toml").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plugin.toml"
            p.write_text(source.replace(f'version = "{__version__}"','version = "0.0.0"',1),encoding="utf-8")
            self.assertFalse(manifest_check(p))
            p.write_text(source.replace("music_provider = true","music_provider = false"),encoding="utf-8")
            self.assertFalse(manifest_check(p))
    def test_packaged_manifest(self):
        root=Path(__file__).resolve().parent.parent
        source=(root/"plugin.toml").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plugin.toml"
            p.write_text(source.replace('"personal_core.astra_plugin"','"src.personal_core.astra_plugin"',1),encoding="utf-8")
            self.assertTrue(manifest_check(p))
            p.write_text(source.replace('command = "python"','command = "other"'),encoding="utf-8")
            self.assertFalse(manifest_check(p))
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(manifest_check(Path(d)/"missing.toml"))

if __name__=="__main__": unittest.main()
