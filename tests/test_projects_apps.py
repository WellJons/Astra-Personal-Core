import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from personal_core.store import Store
from personal_core.workspaces import Workspaces
from personal_core.projects import git_summary
from personal_core.apps import Apps, register_app, unregister_app

class AppsTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.exe=self.root/"example.exe"; self.exe.write_bytes(b"MZfake test file")
        self.apps=Apps(Store(self.root/"apps.db"))
    def test_request_without_launch(self):
        with self.assertRaises(PermissionError): self.apps.add("example",self.exe)
        self.apps.add("example",self.exe,confirmed=True)
        with patch("personal_core.apps.subprocess.Popen") as popen:
            r=self.apps.request("example")
            self.assertFalse(r["started"])
            self.assertEqual(self.apps.request("example")["id"],r["id"])
            self.assertEqual(len(self.apps.pending()),1)
            with self.assertRaises(PermissionError): self.apps.approve(r["id"])
            popen.assert_not_called()
    def test_approval_and_single_use(self):
        self.apps.add("example",self.exe,confirmed=True)
        r=self.apps.request("example")
        with patch("personal_core.apps.sys.platform","win32"),patch("personal_core.apps.subprocess.Popen") as popen:
            popen.return_value.pid=123
            self.assertEqual(self.apps.approve(r["id"],confirmed=True)["status"],"started")
            self.assertEqual(popen.call_count,1)
            self.assertEqual(popen.call_args.args[0],[str(self.exe)])
            with self.assertRaises(PermissionError): self.apps.approve(r["id"],confirmed=True)
    def test_changed_binary(self):
        self.apps.add("example",self.exe,confirmed=True)
        r=self.apps.request("example"); self.exe.write_bytes(b"MZchanged")
        with patch("personal_core.apps.sys.platform","win32"),patch("personal_core.apps.subprocess.Popen") as popen:
            with self.assertRaises(PermissionError): self.apps.approve(r["id"],confirmed=True)
            popen.assert_not_called()
    def test_registration_lifecycle_helpers(self):
        with patch("personal_core.apps.config_dir",return_value=self.root):
            self.assertEqual(register_app("example",self.exe)["status"],"explicit_request_required")
            added=register_app("example",self.exe,confirmed=True)
            self.assertEqual(added["status"],"registered")
            self.assertTrue(added["binary_verified"])
            self.assertFalse(added["launch_requested"])
            self.assertEqual(register_app("example",self.exe,confirmed=True)["status"],"already_registered")
            self.assertEqual(unregister_app("example")["status"],"explicit_request_required")
            removed=unregister_app("example",confirmed=True)
            self.assertTrue(removed["removed"])
            self.assertTrue(removed["pending_launches_revoked"])
            self.assertEqual(unregister_app("example",confirmed=True)["status"],"not_found")

    def test_registered_app_status_exact_path_and_binary_hash(self):
        self.apps.add("example",self.exe,confirmed=True)
        observed={"status":"ok","processes":[{"pid":321,"path":str(self.exe)}],"unverified":[]}
        result=self.apps.status(processes=observed,platform="win32")
        self.assertEqual(result["apps"],[{"alias":"example","status":"running","pids":[321],"process_count":1,"path_verified":True}])
        self.assertFalse(result["captures_window_titles"])
        self.assertFalse(result["captures_command_lines"])
        other=self.root/"other.exe"
        other.write_bytes(b"MZfake test file")
        result=self.apps.status(processes={"status":"ok","processes":[{"pid":321,"path":str(other)}],"unverified":[]},platform="win32")
        self.assertEqual(result["apps"][0]["status"],"not_running")
        self.exe.write_bytes(b"MZchanged")
        result=self.apps.status(processes={"status":"ok","processes":[],"unverified":[]},platform="win32")
        self.assertEqual(result["apps"][0]["status"],"binary_changed")

    def test_unverified_and_unsupported_app_status(self):
        self.apps.add("example",self.exe,confirmed=True)
        result=self.apps.status(processes={"status":"ok","processes":[],"unverified":[{"pid":55,"name":"example.exe"}]},platform="win32")
        self.assertEqual(result["apps"][0]["status"],"running_unverified")
        self.assertEqual(self.apps.status(platform="linux")["status"],"unsupported")

    def test_refresh_revokes_old_launch_and_catalog(self):
        self.apps.add("example",self.exe,confirmed=True)
        req=self.apps.request("example")
        self.assertEqual(self.apps.catalog()["apps"],[{"alias":"example","pending_launches":1}])
        self.assertEqual(self.apps.refresh("example",confirmed=True)["status"],"unchanged")
        self.exe.write_bytes(b"MZupdated")
        with self.assertRaises(PermissionError):self.apps.refresh("example")
        with patch("personal_core.apps.subprocess.Popen") as popen:
            result=self.apps.refresh("example",confirmed=True)
            self.assertTrue(result["refreshed"])
            self.assertEqual(result["revoked"],1)
            self.assertFalse(result["started"])
            popen.assert_not_called()
        self.assertEqual(self.apps.pending(),[])
        self.assertNotEqual(self.apps.request("example")["id"],req["id"])

    def test_targeted_status(self):
        self.apps.add("example",self.exe,confirmed=True)
        other=self.root/"other.exe";other.write_bytes(b"MZother")
        self.apps.add("other",other,confirmed=True)
        with patch("personal_core.apps.enumerate_registered_processes",return_value={"status":"ok","processes":[],"unverified":[]}) as scan:
            result=self.apps.status(platform="win32",alias="example")
            self.assertEqual([x["alias"] for x in result["apps"]],["example"])
            scan.assert_called_once_with({"example.exe"})
            scan.reset_mock()
            self.assertEqual(self.apps.status(platform="win32",alias="missing")["status"],"unknown_alias")
            scan.assert_not_called()

    def test_remove_reject(self):
        self.apps.add("example",self.exe,confirmed=True)
        r=self.apps.request("example")
        self.assertTrue(self.apps.reject(r["id"]))
        self.assertEqual(self.apps.pending(),[])
        self.apps.request("example"); self.assertTrue(self.apps.remove("example"))
        self.assertEqual(self.apps.pending(),[])
    def test_shell_denied(self):
        p=self.root/"cmd.exe"; p.write_bytes(b"MZfake")
        with self.assertRaises(ValueError): self.apps.add("shell",p,confirmed=True)

@unittest.skipUnless(shutil.which("git"),"Git not installed")
class GitTest(unittest.TestCase):
    def test_real_local_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); folder=root/"repo"; folder.mkdir()
            def git(*args):
                subprocess.run(["git","-C",str(folder),*args],check=True,capture_output=True,timeout=10)
            git("init","-b","main")
            w=Workspaces(Store(root/"db.sqlite")); w.add("development","project",folder,"project")
            self.assertEqual(git_summary(w,"development","project")["status"],"unborn_or_unavailable")
            git("-c","user.name=Test","-c","user.email=test@example.invalid","commit","--allow-empty","-m","test")
            r=git_summary(w,"development","project")
            self.assertEqual(r["status"],"ok")
            self.assertEqual(r["branch"],"main")
            self.assertEqual(r["working_tree"],"not_checked")
            self.assertIsNone(r["ahead"])

if __name__=="__main__": unittest.main()
