import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from personal_core.store import Store
from personal_core.skills import Skills,specification
from personal_core.initiative import suggestions, feedback
from datetime import datetime,timedelta,timezone

class SkillsTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.store=Store(Path(tmp.name)/"db.sqlite")
        self.k=Skills(self.store)
    def draft(self):
        return self.k.propose("work","my-health",["system.info","system.disk"])
    def approved(self):
        p=self.draft()
        return self.k.review("work",p["id"],p["hash"],True,confirmed=True)
    def test_validation(self):
        for steps in ([],["shell"],["system.info","system.info"],["ssh"]):
            with self.assertRaises(ValueError): specification("health",steps)
        with self.assertRaises(ValueError): specification("../test",["system.info"])
    def test_review_and_scope(self):
        p=self.draft()
        with self.assertRaises(PermissionError): self.k.review("work",p["id"],p["hash"],True)
        with self.assertRaises(PermissionError): self.k.prepare_run("work",p["id"],p["hash"])
        with self.assertRaises(KeyError): self.k.inspect("personal",p["id"])
        with self.assertRaises(PermissionError): self.k.review("work",p["id"],"wrong",True,confirmed=True)
    def test_run_once(self):
        p=self.approved(); r=self.k.prepare_run("work",p["id"],p["hash"])
        with self.assertRaises(PermissionError): self.k.execute("work",r["id"],p["hash"])
        done=self.k.execute("work",r["id"],p["hash"],confirmed=True)
        self.assertEqual(done["state"],"succeeded")
        self.assertEqual([s["state"] for s in done["steps"]],["succeeded","succeeded"])
        with self.assertRaises(PermissionError): self.k.execute("work",r["id"],p["hash"],confirmed=True)
    def test_revoke(self):
        p=self.approved(); r=self.k.prepare_run("work",p["id"],p["hash"])
        self.k.revoke("work",p["id"])
        with self.assertRaises(PermissionError): self.k.execute("work",r["id"],p["hash"],confirmed=True)
    def test_revoke_mid_run(self):
        p=self.approved(); r=self.k.prepare_run("work",p["id"],p["hash"])
        def first():
            self.k.revoke("work",p["id"]); return {}
        with patch.dict("personal_core.skills.TOOLS",{"system.info":first}):
            done=self.k.execute("work",r["id"],p["hash"],confirmed=True)
        self.assertEqual(done["state"],"stopped")
        self.assertEqual(done["steps"][1]["state"],"skipped")
    def test_interrupt(self):
        p=self.approved(); r=self.k.prepare_run("work",p["id"],p["hash"])
        def stop(): raise KeyboardInterrupt()
        with patch.dict("personal_core.skills.TOOLS",{"system.info":stop}):
            with self.assertRaises(KeyboardInterrupt): self.k.execute("work",r["id"],p["hash"],confirmed=True)
        with self.assertRaises(PermissionError): self.k.interrupt("work",r["id"])
        result=self.k.interrupt("work",r["id"],worker_stopped=True)
        self.assertEqual(result["state"],"uncertain")
        self.assertEqual([s["state"] for s in result["steps"]],["uncertain","skipped"])
    def test_skill_runs_feed_suggestions(self):
        p=self.approved()
        for i in range(3):
            run=self.k.prepare_run("work",p["id"],p["hash"])
            self.k.execute("work",run["id"],p["hash"],confirmed=True)
            with self.store.connect() as db:
                db.execute("UPDATE tasks SET created_at=datetime('now',?) WHERE id IN (SELECT id FROM tasks ORDER BY rowid DESC LIMIT 2)",(f"-{i} days",))
        self.assertEqual(suggestions(self.store,"work"),[])
        self.k.revoke("work",p["id"])
        result=suggestions(self.store,"work")
        self.assertEqual(len(result),1)
        self.assertEqual({x["tool"] for x in result[0]["observations"]},{"system.info","system.disk"})
        self.assertTrue(all(x["n"]==3 and x["active_days"]==3 for x in result[0]["observations"]))
        self.assertFalse(result[0]["auto_execute"])
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tasks WHERE state='succeeded'").fetchone()[0],6)
    def test_failed_steps_are_not_suggested(self):
        for i in range(3):
            p=self.k.propose("work","my-health",["system.info"])
            p=self.k.review("work",p["id"],p["hash"],True,confirmed=True)
            run=self.k.prepare_run("work",p["id"],p["hash"])
            with patch.dict("personal_core.skills.TOOLS",{"system.info":lambda: (_ for _ in ()).throw(RuntimeError("synthetic"))}):
                self.k.execute("work",run["id"],p["hash"],confirmed=True)
            with self.store.connect() as db:
                db.execute("UPDATE tasks SET created_at=datetime('now',?) WHERE id=(SELECT id FROM tasks ORDER BY rowid DESC LIMIT 1)",(f"-{i} days",))
        self.assertEqual(suggestions(self.store,"work"),[])
    def test_suggestions(self):
        for i in range(3):
            ident=self.store.enqueue("work","system.info")
            self.store.transition("work",ident,"queued","running")
            self.store.transition("work",ident,"running","succeeded",{})
            with self.store.connect() as db:
                db.execute("UPDATE tasks SET created_at=datetime('now',?) WHERE id=?",(f"-{i} days",ident))
        self.assertEqual(suggestions(self.store,"personal"),[])
        found=suggestions(self.store,"work")
        self.assertEqual(found[0]["proposal"]["steps"],["system.info"])
        self.assertFalse(found[0]["auto_execute"])
        self.assertIn("latest",found[0]["evidence_summary"])
        self.assertTrue(found[0]["review_required"])
        self.assertEqual(self.k.list("work"),[])
        self.assertEqual(suggestions(self.store,"work",minimum=4),[])
        ident=found[0]["suggestion_id"]
        now=datetime.now(timezone.utc)
        self.assertTrue(feedback(self.store,"work",ident,"snooze_7d",now)["saved"])
        self.assertEqual(suggestions(Store(self.store.path),"work",now=now),[])
        self.assertEqual(len(suggestions(self.store,"work",now=now+timedelta(days=7))),1)
        feedback(self.store,"work",ident,"dismiss",now)
        self.assertEqual(suggestions(self.store,"work",now=now+timedelta(days=7)),[])
        feedback(self.store,"work",ident,"restore",now)
        self.assertEqual(len(suggestions(self.store,"work",now=now)),1)
        draft=self.k.propose("work","already-covered",["system.info","system.disk"])
        self.assertEqual(suggestions(self.store,"work"),[])
        self.k.review("work",draft["id"],draft["hash"],True,confirmed=True)
        self.assertEqual(suggestions(self.store,"work"),[])
        self.k.revoke("work",draft["id"])
        self.assertEqual(len(suggestions(self.store,"work")),1)

if __name__=="__main__": unittest.main()
