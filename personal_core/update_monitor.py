"""Owner-enabled GitHub update event; no download or installation."""
import asyncio
from . import __version__
from .updates import version_tuple

class UpdateMonitor:
    def __init__(self,host,check,interval=21600):
        self.host=host
        self.check=check
        self.interval=interval
        self.enabled=False
        self.listening=False
        self.closed=False
        self.task=None
        self.generation=0
        self.last_version=None
        self.outcome="disabled"

    def eligible(self):
        return self.enabled and self.listening and not self.closed

    def configure(self,enabled):
        self.enabled=enabled is True
        self.reconcile()

    def listeners(self,listening):
        self.listening=listening is True
        self.reconcile()

    def reconcile(self):
        if not self.eligible():
            self.outcome="disabled"
            self.generation+=1
            if self.task and not self.task.done(): self.task.cancel()
            self.task=None
        elif self.task is None or self.task.done():
            self.outcome="checking"
            self.task=asyncio.create_task(self.loop(self.generation))

    async def tick(self,generation):
        if not self.eligible() or generation!=self.generation: return False
        result=await asyncio.to_thread(self.check,__version__)
        if not self.eligible() or generation!=self.generation: return False
        self.outcome=result.get("status","unavailable")
        if self.outcome!="update_available": return False
        version=result.get("latest_version")
        try:
            if version_tuple(version)<=version_tuple(__version__): return False
            if self.last_version and version_tuple(version)<=version_tuple(self.last_version): return False
        except ValueError: return False
        if self.host.host is None: return False
        self.last_version=version
        try:
            await self.host.fire_trigger("on_update_available",{"version":version})
            self.outcome="trigger_sent"
            return True
        except asyncio.CancelledError: raise
        except Exception:
            self.outcome="trigger_failed_no_retry"
            return False

    async def loop(self,generation):
        while self.eligible() and generation==self.generation:
            try: await self.tick(generation)
            except asyncio.CancelledError: raise
            except Exception: self.outcome="unavailable"
            await asyncio.sleep(self.interval)

    def status(self):
        return {"enabled":self.enabled,"listener":self.listening,"monitoring":self.eligible() and self.task is not None and not self.task.done(),"last_outcome":self.outcome,"last_notified_version":self.last_version,"interval_seconds":self.interval,"auto_install":False}

    async def close(self):
        self.closed=True
        task=self.task
        self.reconcile()
        if task: await asyncio.gather(task,return_exceptions=True)
