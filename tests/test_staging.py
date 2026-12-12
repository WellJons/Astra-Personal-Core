import tempfile
import tomllib
import unittest
from pathlib import Path
from scripts.stage_plugin import stage,ROOT

class StageTest(unittest.TestCase):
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

    def test_registry_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"stage"
            stage(dest,registry=True)
            m=tomllib.loads((dest/"plugin.toml").read_text(encoding="utf-8"))
            self.assertEqual(m["plugin"]["id"],"welljons-personal-core")
            self.assertEqual(set(m["permissions"]),{"fire_trigger"})
            original=tomllib.loads((ROOT/"plugin.toml").read_text(encoding="utf-8"))
            self.assertEqual(original["plugin"]["id"],"astra-personal-core")

if __name__=="__main__": unittest.main()
