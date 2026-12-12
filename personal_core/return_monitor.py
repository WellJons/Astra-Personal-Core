"""Opt-in native trigger. No automatic chat, input capture, or arbitrary commands."""
import asyncio
import sys
from .companion import ReturnDetector

def monitor_config(config):
    if not isinstance(config,dict) or config.get("return_enabled") is not True:
        return None
    raw=config.get("return_threshold","15")
    return int(raw) if isinstance(raw,str) and raw in ("5","15","30","60") else None

class ReturnMonitor:
    def __init__(self,host,snapshot,*,platform=None,interval=10,voice=None):
        self.host=host
        self.voice=voice
        self.voice_enabled=False
        self.snapshot=snapshot
        self.platform=sys.platform if platform is None else platform
        self.interval=interval
        self.threshold=None
        self.listening=False
        self.task=None
        self.detector=ReturnDetector()
        self.closed=False
        self.last_outcome="disabled"
        self.generation=0

    def eligible(self):
        return not self.closed and self.platform=="win32" and self.threshold is not None and (self.listening or self.voice_enabled)

    def configure(self,threshold,*,voice_enabled=False):
        voice_enabled=voice_enabled is True and self.voice is not None
        if (threshold,voice_enabled)!=(self.threshold,self.voice_enabled):
            self.threshold=threshold
            self.voice_enabled=voice_enabled
            self.reset()
        self.reconcile()

    def listeners(self,listening):
        listening=bool(listening)
        if listening!=self.listening:
            self.listening=listening
            self.reset()
        self.reconcile()

    def reset(self):
        self.generation+=1
        self.detector=ReturnDetector()
        if self.task and not self.task.done(): self.task.cancel()
        self.task=None

    def reconcile(self):
        if not self.eligible():
            self.last_outcome="disabled" if self.threshold is None else "waiting_for_listener_or_windows"
            if self.task: self.reset()
            return
        if self.task is None or self.task.done():
            self.last_outcome="monitoring"
            self.task=asyncio.create_task(self.loop(self.generation))

    async def tick(self,generation,now=None):
        if not self.eligible() or generation!=self.generation: return False
        metrics=await asyncio.to_thread(self.snapshot)
        if not self.eligible() or generation!=self.generation: return False
        result=self.detector.observe(metrics,self.threshold,now=now)
        if not result.get("returned"): return False
        # The daemon authorizes the event and routes only to saved commands.
        # Never retry an uncertain delivery, never fire a built-in chat trigger.
        try:
            if self.host.host is None:
                self.last_outcome="host_unavailable"
                return False
            # Prefer the saved command if present. Never speak twice for an event.
            if not self.listening and self.voice_enabled:
                self.last_outcome=await self.voice.greet()
                return self.last_outcome=="spoken"
            await self.host.fire_trigger("on_user_return",{"event":"returned_after_idle"})
            self.last_outcome="trigger_sent"
            return True
        except asyncio.CancelledError: raise
        except Exception:
            self.last_outcome="trigger_failed_no_retry"
            return False

    async def loop(self,generation):
        while self.eligible() and generation==self.generation:
            try: await self.tick(generation)
            except asyncio.CancelledError: raise
            except Exception:
                self.last_outcome="sample_failed"
                self.detector=ReturnDetector()
            await asyncio.sleep(self.interval)

    def status(self):
        return {"configured":self.threshold is not None,"threshold_minutes":self.threshold,
                "listener":self.listening,"direct_voice_enabled":self.voice_enabled,"monitoring":self.eligible() and self.task is not None and not self.task.done(),
                "last_outcome":self.last_outcome,"sends_chat":False,"captures_input":False}

    async def close(self):
        self.closed=True
        task=self.task
        self.reset()
        if task:
            await asyncio.gather(task,return_exceptions=True)
