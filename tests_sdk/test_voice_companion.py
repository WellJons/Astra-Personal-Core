import unittest
import asyncio
from unittest.mock import Mock,AsyncMock
from types import SimpleNamespace
from astra_plugin_sdk.proto import plugin_pb2
from personal_core.voice_companion import VoiceCompanion
from personal_core.return_monitor import ReturnMonitor

class VoiceTest(unittest.IsolatedAsyncioTestCase):
    async def test_opt_in_and_native_voice(self):
        host=Mock(speak=AsyncMock(return_value=SimpleNamespace(outcome=plugin_pb2.PLUGIN_SPEECH_OUTCOME_SPOKEN)))
        v=VoiceCompanion(Mock(host=host))
        self.assertEqual(await v.greet(),"disabled_or_busy")
        host.speak.assert_not_called()
        await v.configure({"return_enabled":True,"return_voice":True})
        self.assertEqual(await v.greet(),"spoken")
        host.speak.assert_awaited_once()
        self.assertFalse(v.status()["starts_chat"])
        await v.close()
    async def test_quiet_activity_only_suppresses_direct_greeting(self):
        host=Mock(speak=AsyncMock(return_value=SimpleNamespace(outcome=plugin_pb2.PLUGIN_SPEECH_OUTCOME_SPOKEN)))
        activity=Mock(return_value={"status":"active","mode":"rest"})
        v=VoiceCompanion(Mock(host=host),activity_reader=activity)
        await v.configure({"return_enabled":True,"return_voice":True,"reminders_enabled":True,"reminder_voice":True})
        self.assertEqual(await v.greet(),"quiet_activity")
        activity.return_value={"status":"active","mode":"gaming"}
        self.assertEqual(await v.greet(),"quiet_activity")
        host.speak.assert_not_awaited()
        self.assertEqual(await v.remind("Проверить архив"),"spoken")
        activity.return_value={"status":"inactive","mode":None}
        self.assertEqual(await v.greet(),"spoken")
        self.assertEqual(host.speak.await_count,2)
        await v.close()

    async def test_stopped_no_retry(self):
        host=Mock(speak=AsyncMock(return_value=SimpleNamespace(outcome=plugin_pb2.PLUGIN_SPEECH_OUTCOME_STOPPED)))
        v=VoiceCompanion(Mock(host=host))
        await v.configure({"return_enabled":True,"return_voice":True})
        self.assertEqual(await v.greet(),"stopped")
        host.speak.assert_awaited_once()
    async def test_saved_command_priority(self):
        h=Mock(host=object(),fire_trigger=AsyncMock())
        voice=Mock(greet=AsyncMock(return_value="spoken"))
        snap=Mock(return_value={"status":"ok","idle_seconds":1000})
        m=ReturnMonitor(h,snap,platform="win32",voice=voice)
        m.threshold=15;m.voice_enabled=True;m.listening=True
        await m.tick(0,now=0);snap.return_value={"status":"ok","idle_seconds":1}
        self.assertTrue(await m.tick(0,now=10))
        voice.greet.assert_not_called();h.fire_trigger.assert_awaited_once()
        await m.close()
    async def test_direct_voice_no_listener(self):
        h=Mock(host=object(),fire_trigger=AsyncMock())
        voice=Mock(greet=AsyncMock(return_value="spoken"))
        snap=Mock(return_value={"status":"ok","idle_seconds":1000})
        m=ReturnMonitor(h,snap,platform="win32",voice=voice)
        m.threshold=15;m.voice_enabled=True
        await m.tick(0,now=0);snap.return_value={"status":"ok","idle_seconds":1}
        self.assertTrue(await m.tick(0,now=10))
        voice.greet.assert_awaited_once();h.fire_trigger.assert_not_called()
        await m.close()

    async def test_reminder_requires_own_opt_in(self):
        host=Mock(speak=AsyncMock(return_value=SimpleNamespace(outcome=plugin_pb2.PLUGIN_SPEECH_OUTCOME_SPOKEN)))
        v=VoiceCompanion(Mock(host=host))
        await v.configure({"return_enabled":True,"return_voice":True})
        self.assertEqual(await v.remind("Check archive"),"disabled_or_busy")
        host.speak.assert_not_awaited()
        await v.configure({"reminders_enabled":True,"reminder_voice":True,"language":"ru"})
        self.assertEqual(await v.remind("Проверить архив"),"spoken")
        host.speak.assert_awaited_once_with("Напоминание: Проверить архив")
        self.assertEqual(await v.greet(),"disabled_or_busy")
        await v.close()

    async def test_shared_speech_slot_and_unrelated_config(self):
        started=asyncio.Event()
        release=asyncio.Event()
        async def speak(text):
            started.set()
            await release.wait()
            return SimpleNamespace(outcome=plugin_pb2.PLUGIN_SPEECH_OUTCOME_SPOKEN)
        host=Mock(speak=AsyncMock(side_effect=speak),stop_speaking=AsyncMock())
        v=VoiceCompanion(Mock(host=host))
        await v.configure({"return_enabled":True,"return_voice":True,"reminders_enabled":True,"reminder_voice":True})
        task=asyncio.create_task(v.greet())
        await started.wait()
        self.assertEqual(await v.remind("Test"),"busy")
        await v.configure({"return_enabled":True,"return_voice":True})
        host.stop_speaking.assert_not_awaited()
        release.set()
        self.assertEqual(await task,"spoken")
        host.speak.assert_awaited_once()
        await v.close()
