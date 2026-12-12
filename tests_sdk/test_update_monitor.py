import unittest
from unittest.mock import Mock,AsyncMock
from personal_core.update_monitor import UpdateMonitor

class MonitorTest(unittest.IsolatedAsyncioTestCase):
    async def test_disabled_and_dedup(self):
        h=Mock(host=object(),fire_trigger=AsyncMock())
        check=Mock(return_value={"status":"update_available","latest_version":"9.0.0"})
        m=UpdateMonitor(h,check)
        self.assertFalse(await m.tick(0));check.assert_not_called()
        m.enabled=True;m.listening=True
        self.assertTrue(await m.tick(0))
        self.assertFalse(await m.tick(0))
        h.fire_trigger.assert_awaited_once_with("on_update_available",{"version":"9.0.0"})
        await m.close()
    async def test_no_retry_after_failure(self):
        h=Mock(host=object(),fire_trigger=AsyncMock(side_effect=RuntimeError()))
        m=UpdateMonitor(h,Mock(return_value={"status":"update_available","latest_version":"9.0.0"}))
        m.enabled=True;m.listening=True
        self.assertFalse(await m.tick(0))
        self.assertFalse(await m.tick(0))
        h.fire_trigger.assert_awaited_once()
        await m.close()
    async def test_lifecycle(self):
        h=Mock(host=object(),fire_trigger=AsyncMock())
        m=UpdateMonitor(h,Mock(return_value={"status":"up_to_date"}))
        m.configure(True);self.assertIsNone(m.task)
        m.listeners(True);self.assertTrue(m.status()["monitoring"])
        await m.close();self.assertFalse(m.status()["monitoring"])
