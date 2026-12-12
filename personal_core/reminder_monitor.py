"""Opt-in reminder delivery through saved commands or native voice."""
import asyncio
from datetime import datetime, timezone


class ReminderMonitor:
    def __init__(self, host, store_factory, interval=10, *, voice=None):
        self.host = host
        self.store_factory = store_factory
        self.voice = voice
        self.voice_enabled = False
        self.interval = interval
        self.enabled = False
        self.listening = False
        self.closed = False
        self.task = None
        self.generation = 0
        self.recovered = False
        self.last_outcome = "disabled"

    def eligible(self):
        return self.enabled and (self.listening or self.voice_enabled) and not self.closed

    def configure(self, enabled, *, voice_enabled=False):
        enabled = enabled is True
        voice_enabled = voice_enabled is True and self.voice is not None
        if (enabled,voice_enabled) != (self.enabled,self.voice_enabled):
            self.enabled = enabled
            self.voice_enabled = voice_enabled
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
        if not self.listening and self.voice_enabled and self.voice.pending:
            self.last_outcome = "voice_busy"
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
        direct_voice=not self.listening and self.voice_enabled
        try:
            if direct_voice:
                outcome=await self.voice.remind(item["title"])
                if outcome in ("busy","disabled_or_busy"):
                    await asyncio.to_thread(store.release,item["id"])
                    self.last_outcome="voice_busy_or_disabled"
                    return False
                if outcome!="spoken":
                    await asyncio.to_thread(store.finish,item["id"],"uncertain",current,expected_due=item["due_at_utc"])
                    self.last_outcome="voice_"+outcome
                    return False
            else:
                await self.host.fire_trigger("on_reminder_due", payload)
        except asyncio.CancelledError:
            await asyncio.to_thread(store.finish, item["id"], "uncertain", current, expected_due=item["due_at_utc"])
            raise
        except Exception:
            await asyncio.to_thread(store.finish, item["id"], "uncertain", current, expected_due=item["due_at_utc"])
            self.last_outcome = "trigger_failed_no_retry"
            return False
        await asyncio.to_thread(store.finish, item["id"], "fired", current, expected_due=item["due_at_utc"])
        self.last_outcome = "spoken" if direct_voice else "trigger_sent"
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
            "direct_voice_enabled": self.voice_enabled,
            "delivery_route": "saved_command" if self.enabled and self.listening else "native_voice" if self.enabled and self.voice_enabled else "none",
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
