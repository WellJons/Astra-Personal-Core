import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from personal_core.store import Store
from personal_core.server import create_tokens,load_tokens,make_server
from personal_core.remote import RemoteMemory

class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        self.tokens=load_tokens(create_tokens(root/"tokens.json"))
        self.server=make_server(Store(root/"data.db"),self.tokens,0)
        self.port=self.server.server_port
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join,2)
        self.addCleanup(self.server.shutdown)
    def client(self,scope): return RemoteMemory(self.tokens[scope],self.port)
    def test_roundtrip(self):
        p=self.client("personal")
        ident=p.remember("preference","Краткость")["id"]
        self.assertEqual(p.search("КРАТКОСТЬ")["items"][0]["id"],ident)
        self.assertEqual(self.client("work").search("Краткость")["items"],[])
        self.assertFalse(self.client("work").forget(ident)["deleted"])
        self.assertTrue(p.forget(ident)["deleted"])
    def test_auth(self):
        with self.assertRaises(HTTPError) as err: RemoteMemory("x"*40,self.port).search("")
        self.assertEqual(err.exception.code,401)
    def test_scope_override(self):
        with self.assertRaises(HTTPError) as err: self.client("personal").call("search",{"query":"","scope":"work"})
        self.assertEqual(err.exception.code,400)
    def test_no_overwrite_tokens(self):
        with self.assertRaises(FileExistsError): create_tokens(Path(self.tmp.name)/"tokens.json")

if __name__=="__main__": unittest.main()
