import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch

from personal_core.proactive import local_proactive_brief
from personal_core.reminders import ReminderStore


class ProactiveBriefTests(unittest.TestCase):
    def test_returns_local_projects_reminders_and_routine_proposals(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            now=datetime.now(timezone.utc)
            store=ReminderStore(root/"core.sqlite3")
            store.add("work","Check archive",(now+timedelta(hours=2)).isoformat(),now=now)
            with patch("personal_core.proactive.config_dir",return_value=root), \
                 patch("personal_core.proactive.suggest_continuation",return_value={"status":"ok","candidates":[{"alias":"demo","next_step":"Continue demo"}]}) as projects, \
                 patch("personal_core.proactive.local_suggestions",side_effect=lambda scope,*a:[{"scope":scope,"suggestion_id":"routine:"+scope}] if scope=="work" else []) as routines:
                result=local_proactive_brief(30)
            self.assertEqual(result["lookback_days"],30)
            self.assertEqual(result["status"],"ok")
            self.assertEqual(result["projects"][0]["alias"],"demo")
            self.assertEqual(result["reminders"][0]["title"],"Check archive")
            self.assertEqual(result["reminders"][0]["attention"],"upcoming")
            self.assertEqual(result["routine_suggestions"][0]["scope"],"work")
            self.assertFalse(result["network_called"])
            self.assertFalse(result["auto_resume"])
            self.assertFalse(result["auto_execute"])
            self.assertFalse(result["auto_schedule"])
            projects.assert_called_once_with(30)
            self.assertEqual(routines.call_count,2)

    def test_attention_not_hidden_by_pending_or_rest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime.now(timezone.utc)
            store=ReminderStore(root/"core.sqlite3")
            item=store.add("work","Uncertain delivery",(now+timedelta(seconds=30)).isoformat(),now=now)
            store.claim_due(now+timedelta(seconds=31))
            store.finish(item["id"],"uncertain",now+timedelta(seconds=31))
            for i in range(12):
                store.add("work","Future "+str(i),(now+timedelta(days=2+i)).isoformat(),now=now)
            with patch("personal_core.proactive.config_dir",return_value=root), \
                 patch("personal_core.proactive.read_activity",return_value={"status":"active","mode":"rest"}), \
                 patch("personal_core.proactive.suggest_continuation",side_effect=RuntimeError("test")), \
                 patch("personal_core.proactive.local_suggestions") as routines:
                result=local_proactive_brief()
            self.assertEqual(result["reminders"][0]["id"],item["id"])
            self.assertEqual(result["reminders"][0]["attention"],"needs_review")
            self.assertEqual(result["project_store_status"],"unavailable")
            self.assertEqual(result["routine_suggestions"],[])
            routines.assert_not_called()

    def test_continue_only_and_ambiguous(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ReminderStore(root/"core.sqlite3")
            project={"alias":"demo","resume_tool":"personal_project_resume"}
            with patch("personal_core.proactive.config_dir",return_value=root), patch("personal_core.proactive.read_activity",return_value={"status":"inactive","mode":None}), patch("personal_core.proactive.suggest_continuation",return_value={"candidates":[project]}) as projects, patch("personal_core.proactive.ReminderStore") as store, patch("personal_core.proactive.local_suggestions") as routines:
                result=local_proactive_brief(90,"continue")
                self.assertEqual(result["recommended"]["alias"],"demo")
                self.assertEqual(result["reminder_store_status"],"not_requested")
                self.assertEqual(result["reminders"],[])
                store.assert_not_called()
                routines.assert_not_called()
                projects.return_value={"candidates":[project,{"alias":"other"}]}
                self.assertIsNone(local_proactive_brief(90,"continue")["recommended"])

    def test_attention_prefers_reminder_during_rest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);now=datetime.now(timezone.utc)
            store=ReminderStore(root/"core.sqlite3")
            item=store.add("work","Check archive",(now+timedelta(hours=1)).isoformat(),now=now)
            with patch("personal_core.proactive.config_dir",return_value=root), patch("personal_core.proactive.read_activity",return_value={"status":"active","mode":"rest"}), patch("personal_core.proactive.suggest_continuation",return_value={"candidates":[{"alias":"demo"}]}), patch("personal_core.proactive.local_suggestions") as routines:
                result=local_proactive_brief(90,"attention")
            self.assertEqual(result["recommended"]["id"],item["id"])
            self.assertEqual(result["recommended"]["kind"],"reminder")
            routines.assert_not_called()
        with self.assertRaises(ValueError):local_proactive_brief(90,"other")

    def test_does_not_create_database_when_none_exists(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch("personal_core.proactive.config_dir",return_value=root), \
                 patch("personal_core.proactive.suggest_continuation",return_value={"candidates":[]}), \
                 patch("personal_core.proactive.local_suggestions") as routines:
                result=local_proactive_brief()
            self.assertEqual(result["reminders"],[])
            self.assertEqual(result["routine_suggestions"],[])
            self.assertEqual(result["reminder_store_status"],"not_initialized")
            self.assertFalse((root/"core.sqlite3").exists())
            routines.assert_not_called()


if __name__=="__main__":
    unittest.main()
