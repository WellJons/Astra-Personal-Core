import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from personal_core.devices import Devices
from personal_core.store import Store
from personal_core.inventory import normalize_apps,installed_apps

class InventoryTest(unittest.TestCase):
    def test_normalize(self):
        data=normalize_apps([{"name":"App","version":"1","path":"secret"},{"name":"app","version":"1"},{"name":" App ","version":"2"},{"name":None}])
        self.assertEqual(len(data),2)
        self.assertEqual(set(data[0]),{"name","version"})
    def test_unsupported(self):
        with patch("personal_core.inventory.sys.platform","linux"):
            self.assertEqual(installed_apps()["status"],"unsupported")

class DeviceTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.d=Devices(Store(Path(tmp.name)/"db.sqlite"))
    def test_roundtrip(self):
        ident=self.d.add("Home Mac","mac","home-mac")
        self.assertEqual(self.d.list()[0]["ssh_alias"],"home-mac")
        self.assertTrue(self.d.remove(ident))
        self.assertEqual(self.d.list(),[])
    def test_invalid(self):
        for alias in ("-bad","user@host","a;cmd"):
            with self.assertRaises(ValueError): self.d.add("Home Mac","mac",alias)
        with self.assertRaises(ValueError): self.d.add("Home Mac","unknown")

if __name__=="__main__": unittest.main()
