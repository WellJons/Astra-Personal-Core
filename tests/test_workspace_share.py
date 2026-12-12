import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from personal_core.store import Store
from personal_core.workspaces import Workspaces
from personal_core.share import Handoffs

class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.folder=self.root/"project"; self.folder.mkdir()
        (self.folder/"README.md").write_text("Example",encoding="utf-8")
        (self.folder/".env").write_text("not for preview",encoding="utf-8")
        self.w=Workspaces(Store(self.root/"core.db"))
        self.w.add("development","project",self.folder,"project")
    def test_scoped_preview(self):
        self.assertEqual(self.w.preview("development","project","README.md")["text"],"Example")
        self.assertEqual(self.w.scan("development","project")["items"][0]["path"],"README.md")
        self.assertEqual(len(self.w.scan("development","project")["items"]),1)
        with self.assertRaises(KeyError): self.w.preview("work","project","README.md")
    def test_bad_paths(self):
        for path in ("../core.db","/etc/passwd","C:/secret.txt",".env","foo\\bar","./README.md"):
            with self.assertRaises(ValueError): self.w.preview("development","project",path)
    def test_large(self):
        (self.folder/"large.txt").write_bytes(b"x"*64001)
        with self.assertRaises(ValueError): self.w.preview("development","project","large.txt")
    def test_link(self):
        target=self.root/"private.txt"; target.write_text("outside")
        try: (self.folder/"link.txt").symlink_to(target)
        except OSError: self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError): self.w.preview("development","project","link.txt")

class ShareTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.h=Handoffs(Store(Path(tmp.name)/"share.db"))
    def test_consent_and_once(self):
        d=self.h.draft("public text")
        self.assertEqual(self.h.consume(d["id"])["status"],"unavailable")
        with self.assertRaises(PermissionError): self.h.approve(d["id"],d["hash"])
        with self.assertRaises(PermissionError): self.h.approve(d["id"],"wrong",confirmed=True)
        self.h.approve(d["id"],d["hash"],confirmed=True)
        self.assertEqual(self.h.consume(d["id"])["reference_text"],"public text")
        self.assertEqual(self.h.consume(d["id"])["status"],"unavailable")
    def test_concurrent(self):
        d=self.h.draft("sample"); self.h.approve(d["id"],d["hash"],confirmed=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(self.h.consume,[d["id"],d["id"]]))
        self.assertEqual(sum(r["status"]=="ok" for r in outcomes),1)
    def test_expire_and_revoke(self):
        d=self.h.draft("sample",30)
        with patch("personal_core.share.time.time",return_value=d["expires"]+1):
            with self.assertRaises(PermissionError): self.h.approve(d["id"],d["hash"],confirmed=True)
        self.h.approve(d["id"],d["hash"],confirmed=True)
        self.assertTrue(self.h.revoke(d["id"]))
        self.assertEqual(self.h.consume(d["id"])["status"],"unavailable")
    def test_limit(self):
        with self.assertRaises(ValueError): self.h.draft("x"*16001)
        with self.assertRaises(ValueError): self.h.draft("text",0)

if __name__=="__main__": unittest.main()
