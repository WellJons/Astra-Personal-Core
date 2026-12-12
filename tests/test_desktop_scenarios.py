import json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
from personal_core.desktop_scenarios import Scenarios
from personal_core.store import Store

STEPS=json.dumps([{"action":"invoke","kind":"Hyperlink","name":"Поиск"},{"action":"wait_for","kind":"Edit","name":"Search"},{"action":"set_text","kind":"Edit","name":"Search","text":"{{input}}"}])
class ScenarioTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"core.sqlite3"
        self.s=Scenarios(Store(self.path))
    def save(self,rev=0,steps=STEPS,confirmed=True):
        return self.s.save("music-search","Поиск музыки","Яндекс Музыка.exe",steps,rev,confirmed)
    def inventory(self,**changes):
        return lambda:{"rows":[{"exe":"Яндекс Музыка.exe","hwnd":"123","pid":45,"foreground":True,"visible_flag":True,"minimized":False,"cloaked":False,**changes}]}
    def test_save_prepare_and_restart(self):
        self.assertEqual(self.save(confirmed=False)["status"],"explicit_request_required")
        self.assertEqual(self.save()["revision"],1)
        self.s=Scenarios(Store(self.path))
        self.assertEqual(self.s.catalog("музыка")["total_matches"],1)
        self.assertEqual(self.s.prepare("music-search",platform="win32",inventory=self.inventory())["status"],"input_required")
        result=self.s.prepare("music-search","Sonne",platform="win32",inventory=self.inventory())
        self.assertEqual(result["status"],"preview")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["executes"])
        self.assertEqual(json.loads(result["steps_json"])[2]["text"],"Sonne")
        with self.s.store.connect() as db:
            self.assertNotIn("Sonne",db.execute("SELECT steps_json FROM desktop_scenarios").fetchone()[0])
        self.assertEqual(self.s.prepare("music-search","Song",platform="win32",inventory=self.inventory(exe="chrome.exe"))["status"],"target_not_foreground")
    def test_feedback_and_revision(self):
        self.save()
        self.assertEqual(self.s.feedback("music-search",1,"success")["status"],"explicit_request_required")
        self.assertEqual(self.s.feedback("music-search",1,"success",True)["status"],"recorded")
        self.assertEqual(self.s.catalog()["scenarios"][0]["successes"],1)
        self.assertEqual(self.save()["status"],"revision_conflict")
        self.assertEqual(self.save(1)["revision"],2)
        self.assertEqual(self.s.catalog()["scenarios"][0]["successes"],0)
        self.assertEqual(self.s.feedback("music-search",1,"remove",True)["status"],"revision_conflict")
        self.assertEqual(self.s.feedback("music-search",2,"remove",True)["status"],"removed")
        self.assertEqual(self.s.catalog()["total_matches"],0)
    def test_recreate_does_not_reuse_revision(self):
        first=self.save()["revision"]
        self.assertEqual(self.s.feedback("music-search",first,"remove",True)["status"],"removed")
        later=self.save()["revision"]
        self.assertGreater(later,first)
        self.assertEqual(self.s.feedback("music-search",first,"success",True)["status"],"revision_conflict")
    def test_expected_value_template(self):
        steps=json.dumps([{"action":"expect_value","kind":"Edit","name":"Search","text":"{{input}}","parent_name":"Search panel","region":"top"}])
        self.save(steps=steps)
        r=self.s.prepare("music-search","New song",platform="win32",inventory=self.inventory())
        self.assertEqual(json.loads(r["steps_json"])[0]["text"],"New song")
        self.assertTrue(r["needs_input"])
        with self.assertRaises(ValueError):self.save(1,steps.replace("{{input}}","private literal"))
    def test_no_literal_text_or_coordinates(self):
        with self.assertRaises(ValueError):self.save(steps=STEPS.replace("{{input}}","literal"))
        with self.assertRaises(ValueError):self.s.save("demo","Demo","C:\\app.exe",STEPS,confirmed=True)
        with self.assertRaises(ValueError):self.save(steps=json.dumps([{"action":"invoke","kind":"Button","name":"X","x":10}]))
        self.assertEqual(self.s.catalog()["total_matches"],0)
