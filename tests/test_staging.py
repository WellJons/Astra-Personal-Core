import tempfile
import tomllib
import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.stage_plugin import stage,ROOT

class StageTest(unittest.TestCase):
    def test_stage_rejects_mismatched_version_before_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"source"
            (root/"personal_core").mkdir(parents=True)
            (root/"plugin.toml").write_text((ROOT/"plugin.toml").read_text(encoding="utf-8"),encoding="utf-8")
            (root/"personal_core"/"__init__.py").write_text('__version__ = "0.0.0"\n',encoding="utf-8")
            dest=Path(tmp)/"stage"
            with patch("scripts.stage_plugin.ROOT",root):
                with self.assertRaisesRegex(ValueError,"versions differ"):
                    stage(dest)
            self.assertFalse(dest.exists())

    def test_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"stage"
            version=stage(dest)
            m=tomllib.loads((dest/"plugin.toml").read_text(encoding="utf-8"))
            self.assertEqual(m["plugin"]["version"],version)
            self.assertEqual(m["entry"]["args"],["-m","src.personal_core.astra_plugin"])
            self.assertEqual(set(p.name for p in (dest/"src"/"personal_core").iterdir()),set(p.name for p in (ROOT/"personal_core").glob("*.py")))
            self.assertFalse((dest/".git").exists())
            with self.assertRaises(FileExistsError): stage(dest)


if __name__=="__main__": unittest.main()
