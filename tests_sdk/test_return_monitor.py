import unittest
from unittest.mock import AsyncMock,Mock
from personal_core.return_monitor import ReturnMonitor,monitor_config

class MonitorTest(unittest.IsolatedAsyncioTestCase):
    async def test_config(self):
        self.assertIsNone(monitor_config({}))
        self.assertIsNone(monitor_config({"return_enabled":True,"return_threshold":"1"}))
        self.assertEqual(monitor_config({"return_enabled":True}),15)
    async def test_no_listener_and_opt_in(self):
        h=Mock(host=object(),fire_trigger=AsyncMock())
        snapshot=Mock(return_value={"status":"ok","idle_seconds":1000})
        m=ReturnMonitor(h,snapshot,platform="win32")
        m.threshold=15
        self.assertFalse(await m.tick(0,now=0))
        snapshot.assert_not_called()
        m.listening=True
        self.assertFalse(await m.tick(0,now=0))
        snapshot.return_value={"status":"ok","idle_seconds":1}
        self.assertTrue(await m.tick(0,now=10))
        self.assertFalse(await m.tick(0,now=20))
        h.fire_trigger.assert_awaited_once_with("on_user_return",{"event":"returned_after_idle"})
        await m.close()
    async def test_failure_no_retry(self):
        h=Mock(host=object(),fire_trigger=AsyncMock(side_effect=RuntimeError()))
        s=Mock(return_value={"status":"ok","idle_seconds":1000})
        m=ReturnMonitor(h,s,platform="win32");m.threshold=15;m.listening=True
        await m.tick(0,now=0);s.return_value={"status":"ok","idle_seconds":0}
        self.assertFalse(await m.tick(0,now=10))
        self.assertEqual(m.last_outcome,"trigger_failed_no_retry")
        await m.tick(0,now=20);h.fire_trigger.assert_awaited_once()
        await m.close()
    async def test_lifecycle(self):
        h=Mock(host=object(),fire_trigger=AsyncMock())
        m=ReturnMonitor(h,Mock(return_value={"status":"unsupported"}),platform="win32")
        m.configure(15);self.assertIsNone(m.task)
        m.listeners(True);self.assertIsNotNone(m.task)
        await m.close();self.assertFalse(m.status()["monitoring"])
