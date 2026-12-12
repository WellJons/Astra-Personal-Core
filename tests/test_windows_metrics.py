import sys
import unittest
from unittest.mock import patch
from personal_core.windows_metrics import cpu_percent,collect_windows_metrics

class WindowsMetricsTest(unittest.TestCase):
    def test_cpu_delta(self):
        self.assertEqual(cpu_percent((10,20,10),(30,50,20)),50.0)
        self.assertIsNone(cpu_percent((10,20,10),(10,20,10)))
        self.assertIsNone(cpu_percent((10,20,10),(9,50,20)))
    def test_unsupported(self):
        self.assertEqual(collect_windows_metrics(platform="linux")["status"],"unsupported")
    def test_partial(self):
        with patch("personal_core.windows_metrics._memory",return_value={"available_bytes":100}),patch("personal_core.windows_metrics._power",side_effect=OSError),patch("personal_core.windows_metrics._uptime",return_value={"seconds":20}),patch("personal_core.windows_metrics._cpu_times",side_effect=[(10,20,10),(30,50,20)]):
            result=collect_windows_metrics(platform="win32",kernel=object(),sleep=lambda _:None)
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["cpu_percent"],50)
        self.assertEqual(result["unavailable"],["power"])
    @unittest.skipUnless(sys.platform=="win32","Windows API")
    def test_real_windows(self):
        result=collect_windows_metrics()
        self.assertIn(result["status"],("ok","partial"))
        self.assertGreater(result["memory"]["total_bytes"],0)
        self.assertGreaterEqual(result["uptime"]["seconds"],0)
        if "cpu_percent" in result:self.assertTrue(0<=result["cpu_percent"]<=100)
