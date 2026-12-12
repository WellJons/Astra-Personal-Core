import unittest
from unittest.mock import patch
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin
from personal_core.profile import DEFAULTS
from personal_core import __version__

class DispatchTest(unittest.TestCase):
    def test_tools_and_dispatch(self):
        with patch("personal_core.astra_plugin.load",return_value=DEFAULTS), patch("personal_core.astra_plugin.public_preferences",return_value=DEFAULTS|{"tone":"neutral"}), Harness(PersonalCorePlugin()) as h:
            self.assertEqual(set(h.tool_names()),{"personal_core_status","personal_preferences","personal_preference_feedback","personal_activity_context","personal_dialogue_guidance","personal_system_snapshot","personal_diagnostic_catalog","personal_diagnostic_preview","personal_ssh_batch_preview","personal_skill_preview","personal_read_handoff","personal_register_app","personal_unregister_app","personal_request_app","personal_app_catalog","personal_refresh_app","personal_registered_app_status","personal_diagnostic_route","personal_diagnostic_context","personal_diagnostic_case","personal_diagnostic_cases","personal_workflow_guide","personal_evidence_schema","personal_assess_evidence","personal_save_lesson_draft","personal_find_lessons","personal_lesson_feedback","personal_desktop_windows","personal_desktop_controls","personal_desktop_inspect","personal_desktop_text","personal_desktop_batch","personal_desktop_scenario_save","personal_desktop_scenario_list","personal_desktop_scenario_prepare","personal_desktop_scenario_feedback","personal_music_search","personal_music_play_request","personal_music_verify","personal_project_list","personal_project_find","personal_project_autosave","personal_research_recovery","personal_project_resume","personal_project_save","personal_research_plan","personal_research_checkpoint","personal_research_resume","personal_research_reactivate","personal_check_update","personal_media_sessions","personal_media_control","personal_continuation","personal_resume_target","personal_work_recovery","personal_find_work","personal_continuation_feedback","personal_research_search","personal_research_batch","personal_research_journal","personal_research_lookup","personal_research_sources","personal_research_retry","personal_music_save","personal_music_library","personal_music_pick","personal_music_rename_playlist","personal_music_playlists","personal_music_move","personal_music_save_current","personal_music_remove","personal_initiative_suggestions","personal_initiative_feedback","personal_proactive_brief","personal_reminder_add","personal_reminder_repeat","personal_reminder_list","personal_reminder_cancel"})
            for name in h.tool_names():
                self.assertEqual(h.schema(name)["type"],"object")
            compact=h.call_tool("personal_preferences",situation="chat").json
            self.assertEqual(compact["conversation"]["situation"],"chat")
            self.assertEqual(h.call_tool("personal_dialogue_guidance",situation="music").json["situation"],"music")
            self.assertEqual(h.call_tool("personal_preferences",situation="other").json["status"],"invalid_situation")
            p=h.call_tool("personal_preferences")
            self.assertTrue(p.success)
            self.assertNotIn("tone",p.json["preferences"])
            self.assertEqual(p.json["persona"],"preserve_native")
            self.assertEqual(p.json["preferences"]["work_continuation"],"same_turn")
            self.assertTrue(p.json["conversation"]["avoid_empty_signoff"])
            dialogue=h.call_tool("personal_dialogue_guidance").json
            self.assertEqual(dialogue["persona"],"preserve_native")
            self.assertTrue(dialogue["continue_in_same_turn"])
            with patch("personal_core.astra_plugin.change_preference",return_value={"status":"ok","changed":True}) as change:
                self.assertTrue(h.call_tool("personal_preference_feedback",key="detail",value="concise",confirmed=True).json["changed"])
                change.assert_called_once_with("detail","concise",confirmed=True)
            with patch("personal_core.astra_plugin.change_activity",return_value={"status":"active","mode":"work"}) as activity:
                result=h.call_tool("personal_activity_context",action="start",mode="work",minutes=120,confirmed=True).json
                self.assertEqual(result["mode"],"work")
                activity.assert_called_once_with("start","work",120,confirmed=True)
            d=h.call_tool("personal_system_snapshot")
            self.assertTrue(d.success)
            self.assertEqual(d.json["status"],"disabled")
            self.assertFalse(h.call_tool("personal_core_status").json["local_llm"])
            self.assertEqual(h.call_tool("personal_desktop_windows",query="music").json["status"],"disabled")
            with patch("personal_core.astra_plugin.route_context",return_value={"status":"matched","topic":"dns"}) as route:
                self.assertEqual(h.call_tool("personal_diagnostic_route",symptom="DNS SERVFAIL").json["topic"],"dns")
                route.assert_called_once_with("DNS SERVFAIL","work","")
            with patch("personal_core.astra_plugin.local_case",return_value={"status":"ok","executes":False}) as case:
                self.assertFalse(h.call_tool("personal_diagnostic_case",alias="demo",case_id="incident").json["executes"])
                case.assert_called_once_with("demo","incident","read","","{}",0,False)
            with patch("personal_core.astra_plugin.local_case_catalog",return_value={"status":"ok","cases":[]}) as cases:
                self.assertEqual(h.call_tool("personal_diagnostic_cases",alias="demo").json["cases"],[])
                cases.assert_called_once_with("demo")
            with patch("personal_core.astra_plugin.diagnostic_context",return_value={"status":"ok","executes":False}) as context:
                self.assertFalse(h.call_tool("personal_diagnostic_context",topic="rtsp",observations_json='{"tcp":"pass"}',lesson_query="rtsp timeout").json["executes"])
                context.assert_called_once_with("rtsp",'{"tcp":"pass"}',"work","rtsp timeout")
            guide=h.call_tool("personal_workflow_guide",topic="rtsp").json
            self.assertFalse(guide["executes"])
            self.assertEqual(guide["topic"],"rtsp")
            spec=h.call_tool("personal_evidence_schema",topic="republish").json
            self.assertEqual(spec["observations"][0]["id"],"source")
            data=h.call_tool("personal_assess_evidence",topic="republish",observations_json='{"source":"pass","republish":"fail"}').json
            self.assertEqual(data["failed"],["republish"])
            self.assertIn("receiver",data["missing"])
            self.assertFalse(data["root_cause_confirmed"])
            self.assertEqual(h.call_tool("personal_assess_evidence",topic="rtsp",observations_json='{"tcp":true}').json["status"],"invalid_observations")
            with patch("personal_core.astra_plugin.propose_lesson",return_value={"id":1,"state":"draft","publication_changed":False}) as save:
                r=h.call_tool("personal_save_lesson_draft",scope="work",symptom="test",remedy="check",evidence="synthetic").json
                self.assertEqual(r["state"],"draft")
                self.assertFalse(r["publication_changed"])
                save.assert_called_once_with("work","test","check","synthetic")
            with patch("personal_core.astra_plugin.search_published",return_value={"matches":[]}) as search:
                self.assertEqual(h.call_tool("personal_find_lessons",scope="work",query="test").json["matches"],[])
                search.assert_called_once_with("work","test")
            with patch("personal_core.astra_plugin.record_outcome",return_value={"status":"saved","saved":True}) as feedback:
                self.assertTrue(h.call_tool("personal_lesson_feedback",scope="work",lesson_id=1,lesson_hash="a"*64,case_key="b"*32,outcome="helped").json["saved"])
                feedback.assert_called_once_with("work",1,"a"*64,"b"*32,"helped")
            link=h.call_tool("personal_music_search",service="spotify",query="test song").json
            self.assertEqual(link["status"],"ok")
            self.assertFalse(link["opens_browser"])
            self.assertEqual(h.call_tool("personal_music_search",service="other",query="test").json["status"],"invalid_request")
            prepared=h.call_tool("personal_music_play_request",title="Song",artist="Artist",service="spotify").json
            self.assertEqual(prepared["status"],"ready")
            self.assertFalse(prepared["starts_playback"])
            self.assertTrue(prepared["host_actions_required"])
            self.assertEqual(h.call_tool("personal_music_play_request",track_id=1).json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_verify",target="current",title="Song").json["status"],"disabled")
            with patch("personal_core.astra_plugin.available_projects",return_value=[{"alias":"demo"}]):
                self.assertEqual(h.call_tool("personal_project_list").json["projects"][0]["alias"],"demo")
            with patch("personal_core.astra_plugin.find_projects",return_value={"status":"ok","projects":[]}) as find:
                self.assertEqual(h.call_tool("personal_project_find",query="Demo").json["status"],"ok")
                find.assert_called_once_with("Demo")
            with patch("personal_core.astra_plugin.autosave_checkpoint",return_value={"status":"autosave_disabled","saved":False}) as save:
                self.assertFalse(h.call_tool("personal_project_autosave",alias="demo",expected_revision=0,summary="Milestone",next_step="Next").json["saved"])
                save.assert_called_once_with("demo",0,"Milestone","Next","")
            with patch("personal_core.astra_plugin.recover_research",return_value={"status":"ok","network_called":False}) as recover:
                self.assertFalse(h.call_tool("personal_research_recovery",alias="research-demo").json["network_called"])
                recover.assert_called_once_with("research-demo")
            with patch("personal_core.astra_plugin.read_checkpoint",return_value={"status":"unavailable"}) as read:
                self.assertEqual(h.call_tool("personal_project_resume",alias="demo").json["status"],"unavailable")
                read.assert_called_once_with("demo")
            with patch("personal_core.astra_plugin.save_checkpoint",return_value={"status":"revision_conflict","saved":False}) as save:
                r=h.call_tool("personal_project_save",alias="demo",expected_revision=1,state="active",summary="Test",next_step="Review",blockers="").json
                self.assertFalse(r["saved"])
                save.assert_called_once_with("demo",1,"active","Test","Review","")
            self.assertIn("conversation",p.json)
            with patch("personal_core.astra_plugin.journal_batch",return_value={"status":"complete","results":[]}) as batch:
                self.assertEqual(h.call_tool("personal_research_batch",alias="research-demo",expected_revision=1,queries_json='["one","two"]').json["status"],"complete")
                self.assertEqual(batch.await_args.args[1:],("research-demo",1,'["one","two"]'))
            plan=h.call_tool("personal_research_plan",goal="Compare documentation").json
            self.assertFalse(plan["executes"])
            with patch("personal_core.astra_plugin.save_research",return_value={"status":"saved","saved":True}) as save:
                self.assertTrue(h.call_tool("personal_research_checkpoint",alias="research-demo",expected_revision=0,progress_json="{}").json["saved"])
                save.assert_called_once_with("research-demo",0,"{}")
            with patch("personal_core.astra_plugin.resume_research",return_value={"status":"unavailable"}):
                self.assertEqual(h.call_tool("personal_research_resume",alias="research-demo").json["status"],"unavailable")
            with patch("personal_core.astra_plugin.check_update",return_value={"status":"update_available","installed":False}) as check:
                self.assertEqual(h.call_tool("personal_check_update").json["status"],"update_available")
                check.assert_called_once_with(__version__)
            self.assertEqual(h.call_tool("personal_media_sessions").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_media_control",app_id="current",command="pause").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_media_control",app_id="current",command="seek",value="60").json["status"],"disabled")
            with patch("personal_core.astra_plugin.suggest_continuation",return_value={"status":"ok","candidates":[{"alias":"demo","revision":2}]}) as propose:
                self.assertEqual(h.call_tool("personal_continuation").json["candidates"][0]["alias"],"demo")
                propose.assert_called_once_with(90)
            with patch("personal_core.astra_plugin.resolve_target",return_value={"status":"matched","checkpoint":{"alias":"demo"}}) as resolve:
                self.assertEqual(h.call_tool("personal_resume_target",query="Demo").json["checkpoint"]["alias"],"demo")
            with patch("personal_core.astra_plugin.recover_work",return_value={"status":"matched","history":{"history":[]}}) as recovery:
                self.assertEqual(h.call_tool("personal_work_recovery",query="Demo",history_limit=3).json["status"],"matched")
                recovery.assert_called_once_with("Demo",3,"","")
            with patch("personal_core.astra_plugin.find_work",return_value={"status":"ok","projects":[]}) as find_work:
                self.assertEqual(h.call_tool("personal_find_work",query="archive timeout").json["projects"],[])
                find_work.assert_called_once_with("archive timeout")
                resolve.assert_called_once_with("Demo")
            with patch("personal_core.astra_plugin.record_feedback",return_value={"status":"saved","saved":True}) as feedback:
                self.assertTrue(h.call_tool("personal_continuation_feedback",alias="demo",revision=2,decision="snooze_24h").json["saved"])
                feedback.assert_called_once_with("demo",2,"snooze_24h")
            with patch("personal_core.astra_plugin.journal_page",return_value={"status":"ok","records":[]}) as page:
                self.assertEqual(h.call_tool("personal_research_journal",alias="research-demo").json["records"],[])
                page.assert_called_once_with("research-demo",0)
            with patch("personal_core.astra_plugin.local_source_review",return_value={"status":"ok","sources":[]}) as review:
                self.assertEqual(h.call_tool("personal_research_sources",alias="research-demo",query="docs").json["sources"],[])
                review.assert_called_once_with("research-demo","docs",0)
            with patch("personal_core.astra_plugin.retry_refused_query",return_value={"status":"explicit_request_required"}) as retry:
                self.assertEqual(h.call_tool("personal_research_retry",alias="research-demo",expected_revision=1,query="docs").json["status"],"explicit_request_required")
                self.assertFalse(retry.call_args.args[-1])
            with patch("personal_core.astra_plugin.journal_lookup",return_value={"status":"ok","network_called":False}) as lookup:
                self.assertFalse(h.call_tool("personal_research_lookup",alias="research-demo",query="docs").json["network_called"])
                lookup.assert_called_once_with("research-demo","docs")
            with patch("personal_core.astra_plugin.reactivate_research",return_value={"status":"saved","saved":True}) as activate:
                self.assertTrue(h.call_tool("personal_research_reactivate",alias="research-demo",expected_revision=1,confirmed=True).json["saved"])
                activate.assert_called_once_with("research-demo",1,confirmed=True,blocker_resolved=False)
            self.assertEqual(h.call_tool("personal_music_save",title="Song").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_library").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_remove",track_id=1).json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_playlists").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_pick").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_rename_playlist",playlist="A",new_name="B").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_move",track_id=1,playlist="Focus").json["status"],"disabled")
            self.assertEqual(h.call_tool("personal_music_save_current").json["status"],"disabled")
            with patch("personal_core.astra_plugin.local_suggestions",return_value=[{"reason":"Repeated successful local diagnostics"}]) as suggest:
                result=h.call_tool("personal_initiative_suggestions",scope="work",days=14,minimum=3).json
                self.assertFalse(result["auto_execute"])
                self.assertEqual(len(result["suggestions"]),1)
                suggest.assert_called_once_with("work",14,3)
            with patch("personal_core.astra_plugin.local_feedback",return_value={"status":"saved","saved":True}) as feedback:
                self.assertTrue(h.call_tool("personal_initiative_feedback",scope="work",suggestion_id="routine:system.info",decision="dismiss").json["saved"])
                feedback.assert_called_once_with("work","routine:system.info","dismiss")
            with patch("personal_core.astra_plugin.local_proactive_brief") as brief:
                brief.return_value={"status":"ok","projects":[],"reminders":[],"routine_suggestions":[],"network_called":False,"auto_execute":False}
                r=h.call_tool("personal_proactive_brief").json
                self.assertEqual(r["status"],"ok")
                self.assertFalse(r["network_called"])
                self.assertFalse(r["auto_execute"])
                brief.assert_called_once_with(90,"overview")
                self.assertIn("reminder_delivery",r)
                brief.reset_mock()
                r=h.call_tool("personal_proactive_brief",purpose="continue").json
                brief.assert_called_once_with(90,"continue")
                self.assertNotIn("reminder_delivery",r)
            with patch("personal_core.astra_plugin.local_reminders") as reminders:
                reminders.return_value.add.return_value={"status":"saved","id":"a"*32}
                r=h.call_tool("personal_reminder_add",scope="work",title="Check archive",due_at="2026-12-13T09:00:00+07:00").json
                self.assertEqual(r["status"],"saved")
                self.assertTrue(r["setup_required"])
                reminders.return_value.add.assert_called_once_with("work","Check archive","2026-12-13T09:00:00+07:00")
                reminders.return_value.add.reset_mock()
                repeat=h.call_tool("personal_reminder_repeat",scope="work",title="Daily check",due_at="2026-12-13T09:00:00+07:00",recurrence="daily").json
                self.assertEqual(repeat["status"],"saved")
                reminders.return_value.add.assert_called_once_with("work","Daily check","2026-12-13T09:00:00+07:00",recurrence="daily")
                reminders.return_value.list.return_value={"status":"ok","reminders":[]}
                self.assertEqual(h.call_tool("personal_reminder_list",scope="work").json["reminders"],[])
                reminders.return_value.cancel.return_value={"status":"cancelled","cancelled":True}
                self.assertTrue(h.call_tool("personal_reminder_cancel",scope="work",reminder_id="a"*32).json["cancelled"])
            batch=h.call_tool("personal_ssh_batch_preview",name="linux-health").json
            self.assertTrue(batch["single_ssh_invocation"])
            self.assertTrue(batch["approval_required"])
            self.assertFalse(batch["executed"])
            self.assertEqual(batch["command_count"],4)
            both=h.call_tool("personal_ssh_batch_preview",name="linux-overview").json
            self.assertEqual(both["command_count"],7)
            self.assertTrue(both["approval_required"])
            self.assertFalse(both["executed"])
            self.assertIn("df -h /",batch["remote_command"])
            self.assertEqual(h.call_tool("personal_ssh_batch_preview",name="custom").json["status"],"unknown_scenario")
            catalog=h.call_tool("personal_diagnostic_catalog").json
            self.assertFalse(catalog["executes"])
            preview=h.call_tool("personal_diagnostic_preview",name="linux-health").json
            self.assertFalse(preview["executes"])
            self.assertEqual(len(preview["preview"]["steps"]),4)
            self.assertEqual(h.call_tool("personal_diagnostic_preview",name="arbitrary").json["status"],"unknown_scenario")
            skill=h.call_tool("personal_skill_preview",name="my-health",tool_ids="system.info,system.disk").json
            self.assertEqual(skill["status"],"draft_preview")
            self.assertFalse(skill["executes"])
            self.assertTrue(skill["requires_operator_review"])
            self.assertEqual(h.call_tool("personal_skill_preview",name="bad",tool_ids="shell").json["status"],"invalid")
            with patch("personal_core.astra_plugin.consume_approved",return_value={"status":"unavailable"}) as read:
                self.assertEqual(h.call_tool("personal_read_handoff",handoff_id="test").json["status"],"unavailable")
                read.assert_called_once_with("test")
            with patch("personal_core.astra_plugin.register_app",return_value={"status":"registered","alias":"editor","binary_verified":True}) as register:
                self.assertEqual(h.call_tool("personal_register_app",alias="editor",path="C:/Editor/editor.exe",confirmed=True).json["status"],"registered")
                register.assert_called_once_with("editor","C:/Editor/editor.exe",confirmed=True)
            with patch("personal_core.astra_plugin.unregister_app",return_value={"status":"removed","removed":True}) as unregister:
                self.assertTrue(h.call_tool("personal_unregister_app",alias="editor",confirmed=True).json["removed"])
                unregister.assert_called_once_with("editor",confirmed=True)
            with patch("personal_core.astra_plugin.app_catalog",return_value={"status":"ok","apps":[]}) as catalog:
                self.assertEqual(h.call_tool("personal_app_catalog").json["apps"],[])
                catalog.assert_called_once_with()
            with patch("personal_core.astra_plugin.refresh_app",return_value={"status":"refreshed","refreshed":True}) as refresh:
                self.assertFalse(h.call_tool("personal_refresh_app",alias="editor",confirmed=False).json["refreshed"])
                refresh.assert_not_called()
                self.assertTrue(h.call_tool("personal_refresh_app",alias="editor",confirmed=True).json["refreshed"])
                refresh.assert_called_once_with("editor",confirmed=True)
            with patch("personal_core.astra_plugin.app_status",return_value={"status":"ok","apps":[]}) as app_check:
                self.assertEqual(h.call_tool("personal_registered_app_status").json["status"],"ok")
                app_check.assert_called_once_with("")
                app_check.reset_mock()
                h.call_tool("personal_registered_app_status",alias="editor")
                app_check.assert_called_once_with("editor")
            with patch("personal_core.astra_plugin.request_launch",return_value={"status":"pending_operator","started":False}) as request:
                r=h.call_tool("personal_request_app",alias="editor").json
                self.assertFalse(r["started"])
                request.assert_called_once_with("editor")

if __name__=="__main__": unittest.main()
