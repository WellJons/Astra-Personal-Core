import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.research_journal import ResearchJournal, journal_search, journal_batch


class BatchTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"test.db"
        self.cp=Checkpoints(Store(self.path))
        self.alias="research-demo"
        self.cp.register(self.alias,"Research",confirmed=True)
        self.progress={"kind":"research_v1","goal":"Compare","findings":"","sources":[],"pending":"Find docs","stop_reason":"in_progress"}
        self.cp.save(self.alias,0,"active",json.dumps(self.progress),"Find docs")
        self.j=ResearchJournal(self.cp)
        self.provider=Mock()
        self.provider.status.return_value={"configured":True,"in_flight":False,"cooldown_seconds":0}
        self.provider.search=AsyncMock(return_value=[SimpleNamespace(title="Docs",url="https://example.org/docs",snippet="Example")])
        for name,value in (("checkpoint_db",lambda:self.path),("local_checkpoints",lambda:self.cp)):
            p=patch("personal_core.research_journal."+name,value)
            p.start()
            self.addCleanup(p.stop)

    async def test_batch_and_offline_reuse(self):
        r=await journal_batch(self.provider,self.alias,1,'["one","two"]')
        self.assertEqual(r["status"],"complete")
        self.assertEqual(self.provider.search.await_count,2)
        self.assertEqual(len(self.j.page(self.alias)["records"]),2)
        self.cp.save(self.alias,1,"blocked",json.dumps(self.progress|{"stop_reason":"timeout"}),"Resume")
        self.provider.status.return_value={"configured":False,"in_flight":False}
        r=await journal_search(self.provider,self.alias,2,"one")
        self.assertEqual(r["status"],"existing")
        self.assertEqual(r["record"]["results"][0]["title"],"Docs")
        self.assertFalse(r["network_called"])
        self.assertEqual((await journal_search(self.provider,self.alias,2,"new"))["status"],"research_not_active")
        self.assertEqual(self.provider.search.await_count,2)
        self.cp.set_enabled(self.alias,False,confirmed=True)
        self.assertEqual((await journal_search(self.provider,self.alias,2,"one"))["status"],"unavailable")

    async def test_quota_stops_batch_and_preserves_partial(self):
        async def answer(req):
            if req.query=="first":
                return [SimpleNamespace(title="Docs",url="https://example.org",snippet="Saved")]
            return SimpleNamespace(error_code="quota")
        self.provider.search.side_effect=answer
        r=await journal_batch(self.provider,self.alias,1,'["first","second"]')
        self.assertEqual(r["status"],"stopped")
        self.assertEqual(r["stop_reason"],"quota")
        self.assertEqual(r["results"][0]["record"]["state"],"complete")
        self.assertEqual(r["results"][1]["record"]["state"],"quota")
        self.assertEqual(self.provider.search.await_count,2)
        r=await journal_batch(self.provider,self.alias,1,'["second","third"]')
        self.assertEqual(r["pending"],["third"])
        self.assertEqual(self.provider.search.await_count,2)

    async def test_known_cooldown_does_not_consume_slot(self):
        self.provider.status.return_value={"configured":True,"in_flight":False,"cooldown_seconds":120}
        r=await journal_batch(self.provider,self.alias,1,'["one","two"]')
        self.assertEqual(r["stop_reason"],"provider_cooldown")
        self.assertEqual(r["retry_after_secs"],120)
        self.assertEqual(r["pending"],["one","two"])
        self.assertFalse(r["network_called"])
        self.assertEqual(r["queries_attempted"],0)
        self.assertEqual(self.j.page(self.alias)["records"],[])
        self.provider.search.assert_not_awaited()

    async def test_preflight_refusal_keeps_current_query_pending(self):
        refusals=[
            {"configured":False,"in_flight":False,"cooldown_seconds":0},
            {"configured":True,"in_flight":True,"cooldown_seconds":0},
            {"configured":True,"in_flight":False,"auth_refused":True,"cooldown_seconds":0},
            {"configured":True,"in_flight":False,"cooldown_seconds":60},
        ]
        for status in refusals:
            self.provider.status.return_value=status
            r=await journal_batch(self.provider,self.alias,1,'["one","two"]')
            self.assertEqual(r["status"],"stopped")
            self.assertEqual(r["pending"],["one","two"])
            self.assertFalse(r["network_called"])
            self.assertEqual(r["queries_attempted"],0)
            self.assertEqual(self.j.page(self.alias)["records"],[])
        self.provider.search.assert_not_awaited()

    async def test_invalid_batch_and_pending_never_replay(self):
        for value in ('["one","one"]','["one","two","three"]','{}','[1]'):
            self.assertEqual((await journal_batch(self.provider,self.alias,1,value))["status"],"invalid_request")
        self.j.reserve(self.alias,1,"one")
        r=await journal_batch(self.provider,self.alias,1,'["one","two"]')
        self.assertEqual(r["stop_reason"],"pending")
        self.assertEqual(r["pending"],["two"])
        self.provider.search.assert_not_awaited()
