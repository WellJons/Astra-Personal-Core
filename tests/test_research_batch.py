import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.research_journal import ResearchJournal, journal_search, journal_batch, retry_refused_query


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

    async def test_explicit_refusal_retry_and_audit(self):
        self.provider.search.return_value=SimpleNamespace(error_code="rate_limited")
        await journal_search(self.provider,self.alias,1,"docs")
        self.assertEqual((await retry_refused_query(self.provider,self.alias,1,"docs"))["status"],"explicit_request_required")
        self.provider.status.return_value={"configured":True,"in_flight":False,"cooldown_seconds":60}
        self.assertEqual((await retry_refused_query(self.provider,self.alias,1,"docs",True))["status"],"provider_cooldown")
        self.assertEqual(self.provider.search.await_count,1)
        self.provider.status.return_value={"configured":True,"in_flight":False,"cooldown_seconds":0}
        self.provider.search.return_value=[SimpleNamespace(title="Docs",url="https://example.org",snippet="Saved")]
        result=await retry_refused_query(self.provider,self.alias,1,"docs",True)
        self.assertEqual(result["record"]["state"],"complete")
        self.assertEqual(result["retry_number"],1)
        self.assertEqual(self.j.lookup(self.alias,"docs")["prior_refusals"][0]["state"],"rate_limited")
        self.assertEqual((await retry_refused_query(self.provider,self.alias,1,"docs",True))["status"],"retry_not_allowed")
        self.assertEqual(self.provider.search.await_count,2)

    async def test_retry_limit_and_pending(self):
        self.provider.search.return_value=SimpleNamespace(error_code="quota")
        await journal_search(self.provider,self.alias,1,"docs")
        for _ in range(2):
            self.assertEqual((await retry_refused_query(self.provider,self.alias,1,"docs",True))["record"]["state"],"quota")
        self.assertEqual((await retry_refused_query(self.provider,self.alias,1,"docs",True))["status"],"retry_limit")
        self.j.reserve(self.alias,1,"pending")
        self.assertEqual((await retry_refused_query(self.provider,self.alias,1,"pending",True))["status"],"retry_not_allowed")
        self.assertEqual(self.provider.search.await_count,3)
