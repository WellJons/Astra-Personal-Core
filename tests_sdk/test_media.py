import unittest,sys
from datetime import timedelta
from unittest.mock import patch
from unittest.mock import AsyncMock,Mock
from types import SimpleNamespace
from personal_core.media import MediaController

def player(name="Player",pause=True):
    s=Mock(source_app_user_model_id=name)
    s.get_playback_info.return_value=SimpleNamespace(controls=SimpleNamespace(is_play_enabled=True,is_pause_enabled=pause,is_next_enabled=True,is_previous_enabled=False),playback_status=SimpleNamespace(name="PLAYING"))
    s.try_get_media_properties_async=AsyncMock(return_value=SimpleNamespace(title="Song",artist="Artist"))
    s.try_pause_async=AsyncMock(return_value=True)
    s.try_play_async=AsyncMock(return_value=True)
    s.try_skip_next_async=AsyncMock(return_value=True)
    return s

class MediaTest(unittest.IsolatedAsyncioTestCase):
    def controller(self,players):
        mgr=Mock()
        mgr.get_sessions.return_value=players
        mgr.get_current_session.return_value=players[0] if players else None
        get=AsyncMock(return_value=mgr)
        return MediaController(get,platform="win32"),get
    async def test_disabled(self):
        c,get=self.controller([player()])
        self.assertEqual((await c.sessions())["status"],"disabled")
        self.assertEqual((await c.control("current","pause"))["status"],"disabled")
        get.assert_not_called()
    async def test_exact_target(self):
        a,b=player("A"),player("B")
        c,_=self.controller([a,b]);c.configure(True)
        r=await c.sessions()
        self.assertEqual(r["sessions"][1]["title"],"Song")
        self.assertFalse(r["sessions"][1]["current_app"])
        result=await c.control("B","pause")
        self.assertTrue(result["accepted"]);self.assertFalse(result["playback_verified"])
        a.try_pause_async.assert_not_called();b.try_pause_async.assert_awaited_once()
    async def test_targeted_snapshot(self):
        a,b=player("A"),player("B")
        c,_=self.controller([a,b]);c.configure(True,"B")
        r=await c.sessions("preferred")
        self.assertEqual([x["app_id"] for x in r["sessions"]],["B"])
        a.try_get_media_properties_async.assert_not_awaited()
        b.try_get_media_properties_async.assert_awaited_once()
        r=await c.sessions("current")
        self.assertEqual([x["app_id"] for x in r["sessions"]],["A"])
        self.assertEqual((await c.sessions("missing"))["status"],"no_session")
        c.configure(True)
        self.assertEqual((await c.sessions("preferred"))["status"],"preferred_not_configured")
        duplicate,_=self.controller([player("A"),player("A")]);duplicate.configure(True)
        self.assertEqual((await duplicate.sessions("current"))["status"],"ambiguous_session")
        self.assertEqual((await duplicate.sessions("A"))["status"],"ambiguous_session")

    async def test_ambiguity_and_unsupported(self):
        c,_=self.controller([player("A"),player("A")]);c.configure(True)
        self.assertEqual((await c.control("A","pause"))["status"],"ambiguous_session")
        self.assertEqual((await c.control("current","previous"))["status"],"unsupported_command")
        self.assertEqual((await c.control("current","shell"))["status"],"invalid_request")
    async def test_failure_no_retry(self):
        p=player();p.try_pause_async.side_effect=OSError()
        c,_=self.controller([p]);c.configure(True)
        r=await c.control("current","pause")
        self.assertEqual(r["status"],"outcome_unknown");self.assertIsNone(r["accepted"])
        p.try_pause_async.assert_awaited_once()
    async def test_preferred_no_fallback(self):
        a,b=player("A"),player("B")
        c,_=self.controller([a,b]);c.configure(True,"B")
        self.assertTrue((await c.control("preferred","pause"))["accepted"])
        a.try_pause_async.assert_not_called();b.try_pause_async.assert_awaited_once()
        c.configure(True,"Missing")
        self.assertEqual((await c.control("preferred","pause"))["status"],"no_session")
        c.configure(True)
        self.assertEqual((await c.control("preferred","pause"))["status"],"preferred_not_configured")
    async def test_stop_and_toggle(self):
        s=player();controls=s.get_playback_info().controls
        controls.is_stop_enabled=True;controls.is_play_pause_toggle_enabled=True
        s.try_stop_async=AsyncMock(return_value=True)
        s.try_toggle_play_pause_async=AsyncMock(return_value=True)
        c,_=self.controller([s]);c.configure(True)
        self.assertTrue((await c.control("current","stop"))["accepted"])
        self.assertTrue((await c.control("current","toggle"))["accepted"])
        s.try_stop_async.assert_awaited_once();s.try_toggle_play_pause_async.assert_awaited_once()
    async def test_parameter_controls_and_relative_timeline(self):
        p=player("A");q=player("B")
        info=p.get_playback_info()
        info.controls.is_playback_position_enabled=True
        info.controls.is_shuffle_enabled=True
        info.controls.is_repeat_enabled=True
        info.is_shuffle_active=False
        info.auto_repeat_mode=SimpleNamespace(name="TRACK")
        p.get_timeline_properties.return_value=SimpleNamespace(
            position=timedelta(seconds=40), start_time=timedelta(seconds=10),
            end_time=timedelta(seconds=190), min_seek_time=timedelta(seconds=15),
            max_seek_time=timedelta(seconds=185))
        p.try_change_playback_position_async=AsyncMock(return_value=True)
        p.try_change_shuffle_active_async=AsyncMock(return_value=True)
        p.try_change_auto_repeat_mode_async=AsyncMock(return_value=True)
        c,_=self.controller([p,q]);c.configure(True)
        row=(await c.sessions())["sessions"][0]
        self.assertEqual(row["position_seconds"],30)
        self.assertEqual(row["duration_seconds"],180)
        self.assertEqual(row["max_seek_seconds"],175)
        self.assertEqual(row["repeat"],"track")
        self.assertFalse(row["shuffle"])
        self.assertTrue({"seek","shuffle","repeat"}.issubset(row["commands"]))
        self.assertTrue((await c.control("A","seek","60.5"))["accepted"])
        p.try_change_playback_position_async.assert_awaited_once_with(705_000_000)
        self.assertTrue((await c.control("A","shuffle","off"))["accepted"])
        p.try_change_shuffle_active_async.assert_awaited_once_with(False)
        with patch("personal_core.media.repeat_mode",return_value=2) as mode:
            self.assertTrue((await c.control("A","repeat","context"))["accepted"])
            mode.assert_called_once_with("context")
        p.try_change_auto_repeat_mode_async.assert_awaited_once_with(2)
        for value in ("-1","1.5.2","", "NaN"):
            self.assertEqual((await c.control("A","seek",value))["status"],"invalid_request")
        self.assertEqual((await c.control("A","seek","180"))["status"],"seek_out_of_range")
        self.assertEqual((await c.control("B","seek","60"))["status"],"unsupported_command")
        self.assertEqual((await c.control("A","shuffle","maybe"))["status"],"invalid_request")
        self.assertEqual((await c.control("A","play","unexpected"))["status"],"invalid_request")
        p.try_change_playback_position_async.assert_awaited_once()
        p.try_play_async.assert_not_awaited()

    async def test_relative_seek_from_live_position(self):
        p=player("A")
        p.get_playback_info().controls.is_playback_position_enabled=True
        p.get_timeline_properties.return_value=SimpleNamespace(
            position=timedelta(seconds=40),start_time=timedelta(seconds=10),
            end_time=timedelta(seconds=190),min_seek_time=timedelta(seconds=15),
            max_seek_time=timedelta(seconds=185))
        p.try_change_playback_position_async=AsyncMock(return_value=True)
        c,_=self.controller([p]);c.configure(True)
        self.assertTrue((await c.control("A","seek_relative","+15"))["accepted"])
        p.try_change_playback_position_async.assert_awaited_once_with(550_000_000)
        p.try_change_playback_position_async.reset_mock()
        self.assertTrue((await c.control("A","seek_relative","-10"))["accepted"])
        p.try_change_playback_position_async.assert_awaited_once_with(300_000_000)
        p.try_change_playback_position_async.reset_mock()
        self.assertEqual((await c.control("A","seek_relative","-50"))["status"],"seek_out_of_range")
        self.assertEqual((await c.control("A","seek_relative","NaN"))["status"],"invalid_request")
        p.try_change_playback_position_async.assert_not_awaited()

    async def test_stale_snapshot_is_refused_before_control(self):
        p=player("A")
        p.try_get_media_properties_async=AsyncMock(return_value=SimpleNamespace(
            title="Different song",artist="Artist",album_title=""))
        c,_=self.controller([p]);c.configure(True)
        expected={"title":"Song","artist":"Artist","album":"","duration_seconds":0}
        result=await c.control("A","pause",expected=expected)
        self.assertEqual(result["status"],"stale_session")
        self.assertFalse(result["accepted"])
        p.try_pause_async.assert_not_awaited()

    async def test_placeholder_timeline(self):
        p=player("ru.yandex.desktop.music")
        p.get_playback_info().controls.is_playback_position_enabled=True
        p.get_timeline_properties.return_value=SimpleNamespace(
            position=timedelta(seconds=0),start_time=timedelta(seconds=0),
            end_time=timedelta(milliseconds=15),min_seek_time=timedelta(seconds=0),
            max_seek_time=timedelta(milliseconds=15))
        p.try_change_playback_position_async=AsyncMock(return_value=True)
        c,_=self.controller([p]);c.configure(True)
        row=(await c.sessions("ru.yandex.desktop.music"))["sessions"][0]
        self.assertEqual(row["timeline_status"],"unreliable")
        self.assertEqual(row["reported_duration_seconds"],0.015)
        self.assertNotIn("seek",row["commands"])
        self.assertEqual((await c.control("ru.yandex.desktop.music","seek","0.01"))["status"],"timeline_unavailable")
        p.try_change_playback_position_async.assert_not_awaited()

    async def test_empty(self):
        c,_=self.controller([]);c.configure(True)
        self.assertEqual((await c.sessions())["sessions"],[])
        self.assertEqual((await c.control("current","pause"))["status"],"no_session")
    @unittest.skipUnless(sys.platform=="win32" and sys.version_info<(3,14),"Windows runtime dependency")
    async def test_real_import(self):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
        self.assertTrue(callable(GlobalSystemMediaTransportControlsSessionManager.request_async))
        from personal_core.media import repeat_mode
        self.assertEqual(int(repeat_mode("context")),2)
