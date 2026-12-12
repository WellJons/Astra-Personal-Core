"""Fixed optional return greetings, via the native Astra speech permission.

Not a model turn, chat message, or access to conversation content.
"""
import asyncio
from astra_plugin_sdk.proto import plugin_pb2

MESSAGES={
    "ru":("С возвращением! Продолжим то, на чём остановились, или просто поболтаем?","Рада, что ты вернулся! Чем займёмся?"),
    "en":("Welcome back! Shall we pick up where we left off, or just chat?","Glad you're back! What shall we do?")
}
class VoiceCompanion:
    def __init__(self,plugin):
        self.plugin=plugin
        self.enabled=False
        self.language="ru"
        self.closed=False
        self.pending=False
        self.last_outcome="disabled"
        self.index=0
        self.generation=0

    async def configure(self,config):
        enabled=isinstance(config,dict) and config.get("return_enabled") is True and config.get("return_voice") is True
        if enabled!=self.enabled:self.generation+=1
        self.enabled=enabled
        if isinstance(config,dict) and config.get("language") in MESSAGES:self.language=config["language"]
        if not enabled:
            self.last_outcome="disabled"
            await self.stop()

    async def stop(self):
        if self.pending and self.plugin.host is not None:
            try: await asyncio.wait_for(self.plugin.host.stop_speaking(),timeout=3)
            except Exception: pass

    async def greet(self):
        if self.closed or not self.enabled or self.pending:return "disabled_or_busy"
        host=self.plugin.host
        if host is None or not callable(getattr(host,"speak",None)):return "speech_unavailable"
        generation=self.generation
        text=MESSAGES[self.language][self.index%len(MESSAGES[self.language])]
        self.index+=1
        self.pending=True
        try:
            answer=await host.speak(text)
            if generation!=self.generation:return "settings_changed"
            if answer.outcome==plugin_pb2.PLUGIN_SPEECH_OUTCOME_SPOKEN:self.last_outcome="spoken"
            elif answer.outcome==plugin_pb2.PLUGIN_SPEECH_OUTCOME_STOPPED:self.last_outcome="stopped"
            else:self.last_outcome="not_spoken"
            return self.last_outcome
        except asyncio.CancelledError:
            await self.stop()
            raise
        except Exception:
            self.last_outcome="speech_unavailable"
            return self.last_outcome
        finally:self.pending=False

    def status(self):
        return {"enabled":self.enabled,"speaking":self.pending,"last_outcome":self.last_outcome,"native_voice":True,"starts_chat":False,"auto_retry":False}

    async def close(self):
        self.closed=True
        self.enabled=False
        self.generation+=1
        await self.stop()
