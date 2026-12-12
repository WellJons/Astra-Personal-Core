"""Owner-enabled update checks and optional verified staging, never installation."""
import asyncio
from . import __version__
from .updates import version_tuple

class UpdateMonitor:
    def __init__(self,host,check,interval=21600,*,prepare=None):
        self.host=host
        self.check=check
        self.prepare=prepare
        self.auto_stage=False
        self.stage_task=None
        self.stage_result={"status":"disabled","installed":False}
        self.interval=interval
        self.enabled=False
        self.listening=False
        self.closed=False
        self.task=None
        self.generation=0
        self.last_version=None
        self.outcome="disabled"

    def eligible(self):
        return not self.closed and ((self.enabled and self.listening) or self.auto_stage)

    def configure(self,enabled,*,auto_stage=False):
        enabled=enabled is True
        auto_stage=auto_stage is True and self.prepare is not None
        if (enabled,auto_stage)!=(self.enabled,self.auto_stage):
            self.generation+=1
            if self.task and not self.task.done():self.task.cancel()
            self.task=None
        self.enabled,self.auto_stage=enabled,auto_stage
        if not auto_stage:self.stage_result={"status":"disabled","installed":False}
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

    async def _stage(self,version,generation):
        # A blocking worker may finish staging after settings change; never install.
        if self.stage_task is not None and not self.stage_task.done():return
        if self.stage_result.get("version")==version and self.stage_result.get("status") in ("downloaded_verified","already_staged"):return
        self.stage_result={"status":"preparing","installed":False}
        task=asyncio.create_task(asyncio.to_thread(self.prepare,__version__,version))
        self.stage_task=task
        def consume(done):
            if not done.cancelled():done.exception()
        task.add_done_callback(consume)
        try:result=await asyncio.shield(task)
        except asyncio.CancelledError:raise
        except Exception:result={"status":"unavailable","installed":False}
        if self.auto_stage and generation==self.generation and not self.closed:
            self.stage_result=result

    async def tick(self,generation):
        if not self.eligible() or generation!=self.generation: return False
        result=await asyncio.to_thread(self.check,__version__)
        if not self.eligible() or generation!=self.generation: return False
        self.outcome=result.get("status","unavailable")
        if self.outcome!="update_available": return False
        version=result.get("latest_version")
        try:
            if version_tuple(version)<=version_tuple(__version__): return False
        except ValueError: return False
        if self.auto_stage:
            await self._stage(version,generation)
        if not self.eligible() or generation!=self.generation:return False
        if not (self.enabled and self.listening):return False
        if self.last_version and version_tuple(version)<=version_tuple(self.last_version):return False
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
        return {"enabled":self.enabled,"listener":self.listening,"monitoring":self.eligible() and self.task is not None and not self.task.done(),"last_outcome":self.outcome,"last_notified_version":self.last_version,"interval_seconds":self.interval,"auto_install":False,"auto_stage":self.auto_stage,
                "staging":dict(self.stage_result),"stage_in_flight":self.stage_task is not None and not self.stage_task.done()}

    async def close(self):
        self.closed=True
        task=self.task
        self.reconcile()
        if task: await asyncio.gather(task,return_exceptions=True)
