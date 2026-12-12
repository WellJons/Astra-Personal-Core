import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import tomllib
from personal_core.astra_plugin import PersonalCorePlugin
from personal_core.profile import DEFAULTS

class NativeTest(unittest.IsolatedAsyncioTestCase):
    async def test_preferences(self):
        p=PersonalCorePlugin()
        with patch("personal_core.astra_plugin.public_preferences",return_value={"tone":"friendly"}):
            result=await p.personal_preferences()
            self.assertNotIn("tone",result["preferences"])
            self.assertEqual(result["profile_source"],"local_fallback")
    async def test_diagnostics_default_off(self):
        p=PersonalCorePlugin()
        with patch("personal_core.astra_plugin.load",return_value=DEFAULTS), patch("personal_core.astra_plugin.snapshot") as snapshot:
            self.assertEqual((await p.personal_system_snapshot())["status"],"disabled")
            snapshot.assert_not_called()
    async def test_opt_in_metrics(self):
        p=PersonalCorePlugin()
        with patch("personal_core.astra_plugin.load",return_value=DEFAULTS|{"diagnostics":"on"}), patch("personal_core.astra_plugin.snapshot",return_value={"sample":True}):
            self.assertTrue((await p.personal_system_snapshot())["metrics"]["sample"])
    async def test_manifest(self):
        m=tomllib.loads(Path("plugin.toml").read_text(encoding="utf-8"))
        self.assertEqual(m["capabilities"],{"tools":True,"actions":True,"triggers":True,"web_search":True,"music_provider":True})
        from personal_core import __version__
        self.assertEqual(m["plugin"]["version"],__version__)
        self.assertEqual(set(m["permissions"]),{"fire_trigger","speak"})
        self.assertFalse((await PersonalCorePlugin().personal_core_status())["private_memory_access"])

if __name__=="__main__": unittest.main()
