import tempfile
import sqlite3
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from personal_core.reminders import ReminderStore


class ReminderStoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = ReminderStore(Path(tmp.name) / "core.sqlite3")
        self.now = datetime(2026, 12, 12, 9, 0, tzinfo=timezone.utc)

    def due(self, seconds=120):
        return (self.now + timedelta(seconds=seconds)).isoformat()

    def test_create_and_normalize_offset(self):
        due = (self.now + timedelta(hours=2)).astimezone(timezone(timedelta(hours=7))).isoformat()
        result = self.store.add("work", "Проверить камеры", due, now=self.now)
        self.assertEqual(result["status"], "saved")
        self.assertEqual(result["state"], "pending")
        self.assertEqual(result["due_at_utc"], "2026-12-12T11:00:00Z")
        self.assertEqual(self.store.list("work")["reminders"][0]["id"], result["id"])

    def test_reject_unsafe_or_ambiguous_values(self):
        for due in ("2026-12-12T10:00:00", "not-a-date", "2026-12-12T09:00:10+00:00"):
            with self.assertRaises(ValueError):
                self.store.add("personal", "Reminder", due, now=self.now)
        with self.assertRaises(ValueError):
            self.store.add("personal", "x" * 161, self.due(), now=self.now)
        with self.assertRaises(ValueError):
            self.store.add("unknown", "Reminder", self.due(), now=self.now)

    def test_scope_isolation_and_cancel(self):
        a = self.store.add("work", "Work item", self.due(), now=self.now)
        self.store.add("personal", "Personal item", self.due(), now=self.now)
        self.assertEqual(len(self.store.list("work")["reminders"]), 1)
        self.assertFalse(self.store.cancel("personal", a["id"])["cancelled"])
        self.assertTrue(self.store.cancel("work", a["id"])["cancelled"])
        self.assertEqual(self.store.list("work")["reminders"], [])

    def test_claim_once_and_finish(self):
        item = self.store.add("work", "Due now", self.due(30), now=self.now)
        self.assertIsNone(self.store.claim_due(self.now))
        due_now = self.now + timedelta(seconds=31)
        claimed = self.store.claim_due(due_now)
        self.assertEqual(claimed["id"], item["id"])
        self.assertIsNone(self.store.claim_due(due_now))
        self.assertTrue(self.store.finish(item["id"], "fired", due_now))
        self.assertFalse(self.store.finish(item["id"], "fired", due_now))
        self.assertEqual(self.store.counts()["fired"], 1)

    def test_uncertain_delivery_is_not_replayed(self):
        item = self.store.add("work", "Maybe delivered", self.due(30), now=self.now)
        due_now = self.now + timedelta(seconds=31)
        self.store.claim_due(due_now)
        self.assertTrue(self.store.finish(item["id"], "uncertain", due_now))
        self.assertIsNone(self.store.claim_due(due_now))
        self.assertEqual(self.store.list("work")["reminders"][0]["state"], "uncertain")

    def test_stale_reminders_expire_and_interrupted_delivery_recovers(self):
        item = self.store.add("work", "Old", self.due(30), now=self.now)
        self.store.claim_due(self.now + timedelta(seconds=31))
        self.assertEqual(self.store.recover_inflight(self.now + timedelta(days=2)), 1)
        self.assertEqual(self.store.list("work")["reminders"][0]["state"], "uncertain")
        self.store.add("work", "Missed", self.due(40), now=self.now)
        self.assertEqual(self.store.expire_stale(self.now + timedelta(days=2)), 1)
        states = {x["title"]: x["state"] for x in self.store.list("work")["reminders"]}
        self.assertEqual(states["Missed"], "missed")
        self.assertEqual(states["Old"], "uncertain")

    def test_existing_database_migration(self):
        path=self.store.path.with_name("old.sqlite3")
        with closing(sqlite3.connect(path)) as db:
            with db:
                db.execute("""CREATE TABLE reminders(id TEXT PRIMARY KEY,scope TEXT NOT NULL,title TEXT NOT NULL,
                    due_at_utc TEXT NOT NULL,due_at_display TEXT NOT NULL,state TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,dispatched_at TEXT)""")
                db.execute("INSERT INTO reminders(id,scope,title,due_at_utc,due_at_display,state) VALUES(?,?,?,?,?,'pending')",
                           ("a"*32,"work","Old",self.due(),self.due()))
        old=ReminderStore(path)
        self.assertEqual(old.list("work")["reminders"][0]["recurrence"],"none")
        self.assertEqual(ReminderStore(path).list("work")["reminders"][0]["title"],"Old")

    def test_repeat_advances_at_fixed_offset_and_reopens(self):
        due=(self.now+timedelta(minutes=1)).astimezone(timezone(timedelta(hours=7))).isoformat()
        item=self.store.add("work","Daily",due,now=self.now,recurrence="daily")
        t=self.now+timedelta(minutes=2)
        claimed=self.store.claim_due(t)
        self.assertTrue(self.store.finish(item["id"],"fired",t,expected_due=claimed["due_at_utc"]))
        reopened=ReminderStore(self.store.path)
        row=reopened.list("work")["reminders"][0]
        self.assertEqual(row["due_at"],"2026-12-13T16:01:00+07:00")
        self.assertEqual(row["last_outcome"],"fired")
        self.assertIsNone(reopened.claim_due(t))
        next_item=reopened.claim_due(t+timedelta(days=1))
        self.assertFalse(reopened.finish(item["id"],"fired",t+timedelta(days=1),expected_due=claimed["due_at_utc"]))
        self.assertTrue(reopened.finish(item["id"],"uncertain",t+timedelta(days=1),expected_due=next_item["due_at_utc"]))
        self.assertEqual(reopened.list("work")["reminders"][0]["last_outcome"],"uncertain")

    def test_stale_series_skips_and_cancel_during_delivery(self):
        item=self.store.add("work","Weekly",self.due(60),now=self.now,recurrence="weekly")
        later=self.now+timedelta(days=30)
        self.assertEqual(self.store.expire_stale(later),1)
        row=self.store.list("work")["reminders"][0]
        self.assertEqual(row["skipped_occurrences"],5)
        self.assertEqual(row["last_outcome"],"missed")
        self.assertIsNone(self.store.claim_due(later))
        future=self.now+timedelta(days=35,minutes=2)
        self.assertEqual(self.store.claim_due(future)["id"],item["id"])
        result=self.store.cancel("work",item["id"])
        self.assertTrue(result["cancelled"])
        self.assertTrue(result["in_flight_may_deliver"])
        self.assertFalse(self.store.finish(item["id"],"fired",future))
        self.assertEqual(self.store.list("work")["reminders"],[])

    def test_restart_skips_uncertain_occurrence(self):
        item=self.store.add("work","Daily",self.due(60),now=self.now,recurrence="daily")
        t=self.now+timedelta(minutes=2)
        self.store.claim_due(t)
        reopened=ReminderStore(self.store.path)
        self.assertEqual(reopened.recover_inflight(t),1)
        self.assertIsNone(reopened.claim_due(t))
        self.assertEqual(reopened.list("work")["reminders"][0]["last_outcome"],"uncertain")
        self.assertEqual(reopened.claim_due(t+timedelta(days=1))["id"],item["id"])


if __name__ == "__main__":
    unittest.main()
