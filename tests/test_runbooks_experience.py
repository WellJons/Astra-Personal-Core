import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from personal_core.runbooks import plan,invocation,execute,remote_command
from personal_core.experience import Experience
from personal_core.store import Store

class RunbookTest(unittest.TestCase):
    def test_preview(self):
        self.assertEqual(len(plan("linux-health")["steps"]),4)
        self.assertTrue(plan("linux-network")["read_only"])
    def test_one_invocation(self):
        args=invocation("linux-health","my-server")
        self.assertEqual(args[-2],"my-server")
        self.assertIn("StrictHostKeyChecking=yes",args)
        self.assertIn("df -h /",args[-1])
        self.assertIn("exit \"$failed\"",args[-1])
    def test_remote_batch_preview(self):
        command=remote_command('linux-network')
        self.assertIn('ip -brief link',command)
        self.assertIn('ss -s',command)
        self.assertIn('exit "$failed"',command)
        self.assertEqual(invocation('linux-network','host')[-1],command)
        with self.assertRaises(ValueError):remote_command('custom')
    def test_invalid_inputs(self):
        for alias in ("-oProxyCommand=x","a;whoami","user@host","a b"):
            with self.assertRaises(ValueError): invocation("linux-health",alias)
        with self.assertRaises(ValueError): invocation("custom","host")
    def test_confirmation(self):
        with patch("personal_core.runbooks.subprocess.run") as run:
            with self.assertRaises(PermissionError): execute("linux-health","host")
            run.assert_not_called()
    def test_execute_mock(self):
        with patch("personal_core.runbooks.shutil.which",return_value="/usr/bin/ssh"), patch("personal_core.runbooks.subprocess.run") as run:
            run.return_value.returncode=1
            self.assertEqual(execute("linux-health","host",confirmed=True)["status"],"failed_or_partial")
            self.assertEqual(run.call_count,1)
            self.assertFalse(run.call_args.kwargs["shell"])

class ExperienceTest(unittest.TestCase):
    def test_review_and_scope(self):
        with tempfile.TemporaryDirectory() as root:
            e=Experience(Store(Path(root)/"core.db"))
            ident=e.record("work","Timeout","Check route","Confirmed test")
            self.assertEqual(e.find("work","timeout"),[])
            self.assertEqual(len(e.find("work","timeout",True)),1)
            with self.assertRaises(PermissionError): e.review("work",ident,True)
            with self.assertRaises(ValueError): e.review("personal",ident,True,confirmed=True)
            e.review("work",ident,True,confirmed=True)
            self.assertEqual(e.find("personal","timeout"),[])
            self.assertEqual(e.find("work","TIMEOUT")[0]["state"],"verified")
            with self.assertRaises(ValueError): e.review("work",ident,False,confirmed=True)

if __name__=="__main__": unittest.main()
