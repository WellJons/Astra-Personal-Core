"""Fixed optional return greetings, via the native Astra speech permission.

Not a model turn, chat message, or access to conversation content.
"""
import asyncio
from .activity import read_activity
from astra_plugin_sdk.proto import plugin_pb2

MESSAGES={
    "ru":("С возвращением! Рада снова тебя видеть.","Привет! Я рядом.","О, ты вернулся!","Рада, что ты снова здесь."),
    "en":("Welcome back! Glad to see you again.","Hi! I'm here.","Oh, you're back!","Glad you're here again.")
}
class VoiceCompanion:
    def __init__(self,plugin,activity_reader=read_activity):
        self.plugin=plugin
        self.activity_reader=activity_reader
        self.enabled=False
        self.reminder_enabled=False
        self.active_kind=None
        self.language="ru"
        self.closed=False
        self.pending=False
        self.last_outcome="disabled"
        self.index=0
        self.generation=0

    async def configure(self,config):
        cfg=config if isinstance(config,dict) else {}
        self.enabled=cfg.get("return_enabled") is True and cfg.get("return_voice") is True
        self.reminder_enabled=cfg.get("reminders_enabled") is True and cfg.get("reminder_voice") is True
        self.language=cfg.get("language") if cfg.get("language") in MESSAGES else "ru"
        if self.active_kind and not self._allowed(self.active_kind):
            self.generation+=1
            await self.stop()
        if not (self.enabled or self.reminder_enabled):self.last_outcome="disabled"

    def _allowed(self,kind):
        return not self.closed and (self.enabled if kind=="greeting" else self.reminder_enabled)

    async def stop(self):
        if self.pending and self.plugin.host is not None:
            try: await asyncio.wait_for(self.plugin.host.stop_speaking(),timeout=3)
            except Exception: pass

    async def greet(self):
        if not self._allowed("greeting") or self.pending:return "disabled_or_busy"
        generation=self.generation
        try:activity=await asyncio.to_thread(self.activity_reader)
        except (OSError,ValueError,RuntimeError):activity={}
        if generation!=self.generation or not self._allowed("greeting") or self.pending:return "disabled_or_busy"
        if isinstance(activity,dict) and activity.get("status")=="active" and activity.get("mode") in ("rest","gaming"):
            self.last_outcome="quiet_activity"
            return self.last_outcome
        text=MESSAGES[self.language][self.index%len(MESSAGES[self.language])]
        self.index+=1
        return await self._speak("greeting",text)

    async def remind(self,title):
        if not isinstance(title,str) or not title.strip() or len(title)>160 or any(ord(c)<32 or ord(c)==127 for c in title):
            return "invalid_title"
        prefix="Напоминание: " if self.language=="ru" else "Reminder: "
        return await self._speak("reminder",prefix+title.strip())

    async def _speak(self,kind,text):
        if not self._allowed(kind):return "disabled_or_busy"
        if self.pending:return "busy"
        host=self.plugin.host
        if host is None or not callable(getattr(host,"speak",None)):return "speech_unavailable"
        generation=self.generation
        self.pending=True
        self.active_kind=kind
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
        finally:
            self.pending=False
            self.active_kind=None

    def status(self):
        return {"enabled":self.enabled,"reminder_enabled":self.reminder_enabled,"active_kind":self.active_kind,"speaking":self.pending,"last_outcome":self.last_outcome,"native_voice":True,"direct_greeting_respects_rest_and_gaming":True,"starts_chat":False,"auto_retry":False}

    async def close(self):
        self.closed=True
        self.enabled=False
        self.reminder_enabled=False
        self.generation+=1
        await self.stop()
