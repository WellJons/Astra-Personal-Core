import asyncio
import tempfile
import threading
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import AsyncMock,Mock
from personal_core.reminders import ReminderStore
from personal_core.reminder_monitor import ReminderMonitor

class ReminderMonitorTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=ReminderStore(Path(self.tmp.name)/"core.sqlite3")
        self.now=datetime.now(timezone.utc)
        self.store.add("work","Check camera archive",(self.now+timedelta(seconds=31)).isoformat(),now=self.now)
        self.host=Mock(host=object(),fire_trigger=AsyncMock())
        self.monitor=ReminderMonitor(self.host,lambda:self.store,interval=1)
        self.addAsyncCleanup(self.monitor.close)

    async def test_requires_opt_in_and_listener(self):
        self.assertFalse(await self.monitor.tick(0,now=self.now+timedelta(minutes=1)))
        self.host.fire_trigger.assert_not_awaited()
        self.monitor.enabled=True
        self.assertFalse(await self.monitor.tick(0,now=self.now+timedelta(minutes=1)))
        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"pending")
        self.monitor.listening=True
        self.assertTrue(await self.monitor.tick(0,now=self.now+timedelta(minutes=1)))
        self.host.fire_trigger.assert_awaited_once()
        self.assertEqual(self.store.counts()["fired"],1)

    async def test_failure_is_uncertain_and_not_retried(self):
        self.host.fire_trigger.side_effect=RuntimeError("synthetic")
        self.monitor.enabled=True;self.monitor.listening=True
        self.assertFalse(await self.monitor.tick(0,now=self.now+timedelta(minutes=1)))
        self.assertEqual(self.monitor.last_outcome,"trigger_failed_no_retry")
        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"uncertain")
        await self.monitor.tick(0,now=self.now+timedelta(minutes=2))
        self.host.fire_trigger.assert_awaited_once()

    async def test_host_unavailable_keeps_reminder_pending(self):
        self.host.host=None;self.monitor.enabled=True;self.monitor.listening=True
        self.assertFalse(await self.monitor.tick(0,now=self.now+timedelta(minutes=1)))
        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"pending")
        self.host.fire_trigger.assert_not_awaited()

    async def test_restart_recovers_inflight_without_replay(self):
        self.store.claim_due(self.now+timedelta(minutes=1))
        self.monitor.enabled=True;self.monitor.listening=True
        self.assertFalse(await self.monitor.tick(0,now=self.now+timedelta(minutes=1)))
        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"uncertain")
        self.host.fire_trigger.assert_not_awaited()

    async def test_cancel_during_claim_releases_pending_reminder(self):
        started = threading.Event()
        unblock = threading.Event()
        base = self.store

        class SlowClaimStore:
            def __getattr__(self, name):
                return getattr(base, name)

            def claim_due(self, now=None):
                started.set()
                if not unblock.wait(3):
                    raise RuntimeError("test claim was not released")
                return base.claim_due(now)

        self.monitor.store_factory = SlowClaimStore
        self.monitor.enabled = True
        self.monitor.listening = True
        task = asyncio.create_task(self.monitor.tick(0, now=self.now+timedelta(minutes=1)))
        self.assertTrue(await asyncio.to_thread(started.wait, 2))
        task.cancel()
        await asyncio.sleep(0)
        unblock.set()
        with self.assertRaises(asyncio.CancelledError):
            await task

        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"pending")
        self.monitor.store_factory = lambda: self.store
        self.assertTrue(await self.monitor.tick(0, now=self.now+timedelta(minutes=2)))
        self.assertEqual(self.store.counts()["fired"],1)
        self.host.fire_trigger.assert_awaited_once()

    async def test_recurring_delivery_and_no_duplicate(self):
        self.monitor.enabled=True;self.monitor.listening=True
        t=self.now+timedelta(minutes=2)
        await self.monitor.tick(0,now=t)
        item=self.store.add("work","Daily",(t+timedelta(minutes=1)).isoformat(),now=t,recurrence="daily")
        due=t+timedelta(minutes=2)
        self.assertTrue(await self.monitor.tick(0,now=due))
        self.assertFalse(await self.monitor.tick(0,now=due))
        self.assertTrue(await self.monitor.tick(0,now=due+timedelta(days=1)))
        self.assertEqual(self.host.fire_trigger.await_count,3)
        row=self.store.list("work")["reminders"][0]
        self.assertEqual(row["id"],item["id"])
        self.assertEqual(row["last_outcome"],"fired")

    async def test_direct_voice_and_saved_command_priority(self):
        voice=Mock(pending=False,remind=AsyncMock(return_value="spoken"))
        self.monitor.voice=voice
        self.monitor.enabled=True
        self.monitor.voice_enabled=True
        t=self.now+timedelta(minutes=1)
        self.assertTrue(await self.monitor.tick(0,now=t))
        self.assertEqual(self.monitor.last_outcome,"spoken")
        voice.remind.assert_awaited_once_with("Check camera archive")
        self.host.fire_trigger.assert_not_awaited()
        self.store.add("work","Another",(t+timedelta(minutes=1)).isoformat(),now=t)
        self.monitor.listening=True
        self.assertTrue(await self.monitor.tick(0,now=t+timedelta(minutes=2)))
        self.host.fire_trigger.assert_awaited_once()
        voice.remind.assert_awaited_once()

    async def test_busy_voice_preserves_pending_and_refusal_no_retry(self):
        voice=Mock(pending=True,remind=AsyncMock(return_value="not_spoken"))
        self.monitor.voice=voice
        self.monitor.enabled=True;self.monitor.voice_enabled=True
        t=self.now+timedelta(minutes=1)
        self.assertFalse(await self.monitor.tick(0,now=t))
        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"pending")
        voice.remind.assert_not_awaited()
        voice.pending=False
        self.assertFalse(await self.monitor.tick(0,now=t))
        self.assertEqual(self.store.list("work")["reminders"][0]["state"],"uncertain")
        self.assertFalse(await self.monitor.tick(0,now=t))
        voice.remind.assert_awaited_once()

if __name__=="__main__":unittest.main()
