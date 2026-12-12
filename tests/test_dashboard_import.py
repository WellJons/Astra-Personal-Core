import unittest
import importlib

class DashboardImportTest(unittest.TestCase):
    def test_import_no_window(self):
        module=importlib.import_module("personal_core.dashboard")
        self.assertTrue(callable(module.launch))

if __name__=="__main__": unittest.main()
