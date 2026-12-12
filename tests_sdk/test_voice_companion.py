import unittest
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
