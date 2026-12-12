"""Opt-in reminder delivery through saved native Astra commands only."""
import asyncio
from datetime import datetime, timezone


class ReminderMonitor:
    def __init__(self, host, store_factory, interval=10):
        self.host = host
        self.store_factory = store_factory
        self.interval = interval
        self.enabled = False
        self.listening = False
        self.closed = False
        self.task = None
        self.generation = 0
        self.recovered = False
        self.last_outcome = "disabled"

    def eligible(self):
        return self.enabled and self.listening and not self.closed

    def configure(self, enabled):
        enabled = enabled is True
        if enabled != self.enabled:
            self.enabled = enabled
            self.reset()
        self.reconcile()

    def listeners(self, listening):
        listening = listening is True
        if listening != self.listening:
            self.listening = listening
            self.reset()
        self.reconcile()

    def reset(self):
        self.generation += 1
        if self.task and not self.task.done():
            self.task.cancel()
        self.task = None

    def reconcile(self):
        if not self.eligible():
            self.last_outcome = "disabled" if not self.enabled else "waiting_for_listener"
            if self.task:
                self.reset()
            return
        if self.task is None or self.task.done():
            self.generation += 1
            self.last_outcome = "monitoring"
            self.task = asyncio.create_task(self.loop(self.generation))

    async def _claim_due(self, store, current):
        # Cancelling asyncio.to_thread does not stop its worker thread. Shield the
        # claim and release it if the monitor is disabled while SQLite is claiming.
        claim = asyncio.create_task(asyncio.to_thread(store.claim_due, current))
        try:
            return await asyncio.shield(claim)
        except asyncio.CancelledError:
            try:
                item = await claim
            except Exception:
                item = None
            if item is not None:
                store.release(item["id"])
            raise

    async def tick(self, generation, now=None):
        if not self.eligible() or generation != self.generation:
            return False
        if self.host.host is None:
            self.last_outcome = "host_unavailable"
            return False
        store = await asyncio.to_thread(self.store_factory)
        if not self.recovered:
            await asyncio.to_thread(store.recover_inflight, now)
            self.recovered = True
        current = datetime.now(timezone.utc) if now is None else now
        await asyncio.to_thread(store.expire_stale, current)
        item = await self._claim_due(store, current)
        if item is None:
            self.last_outcome = "idle"
            return False
        if not self.eligible() or generation != self.generation:
            await asyncio.to_thread(store.release, item["id"])
            return False
        payload = {
            "reminder_id": item["id"],
            "scope": item["scope"],
            "title": item["title"],
            "due_at": item["due_at_display"],
            "due_at_utc": item["due_at_utc"],
        }
        try:
            await self.host.fire_trigger("on_reminder_due", payload)
        except asyncio.CancelledError:
            await asyncio.to_thread(store.finish, item["id"], "uncertain", current, expected_due=item["due_at_utc"])
            raise
        except Exception:
            await asyncio.to_thread(store.finish, item["id"], "uncertain", current, expected_due=item["due_at_utc"])
            self.last_outcome = "trigger_failed_no_retry"
            return False
        await asyncio.to_thread(store.finish, item["id"], "fired", current, expected_due=item["due_at_utc"])
        self.last_outcome = "trigger_sent"
        return True

    async def loop(self, generation):
        while self.eligible() and generation == self.generation:
            try:
                await self.tick(generation)
            except asyncio.CancelledError:
                raise
            except Exception:
                self.last_outcome = "unavailable"
            await asyncio.sleep(self.interval)

    def status(self):
        return {
            "enabled": self.enabled,
            "listener": self.listening,
            "monitoring": self.eligible() and self.task is not None and not self.task.done(),
            "last_outcome": self.last_outcome,
            "interval_seconds": self.interval,
            "one_time_only": False,
            "recurrences": ["daily","weekly"],
            "fixed_offset": True,
            "auto_send_chat": False,
            "auto_execute": False,
        }

    async def close(self):
        self.closed = True
        task = self.task
        self.reset()
        if task:
            await asyncio.gather(task, return_exceptions=True)
