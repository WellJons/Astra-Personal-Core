import tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch,AsyncMock,Mock
from astra_plugin_sdk import WebSearchHit
from personal_core.checkpoints import Checkpoints
from personal_core.store import Store
from personal_core.research_journal import journal_search

class SearchTest(unittest.IsolatedAsyncioTestCase):
    async def test_real_save_path_with_mock_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.db";cp=Checkpoints(Store(path))
            cp.register("research-demo","Example",confirmed=True)
            cp.save("research-demo",0,"active",json.dumps({"kind":"research_v1","goal":"Test","findings":"","sources":[],"pending":"Next","stop_reason":"in_progress"}),"Next")
            provider=Mock(status=Mock(return_value={"configured":True,"in_flight":False}),search=AsyncMock(return_value=[WebSearchHit(title="Docs",url="https://example.org",snippet="Example")]))
            with patch("personal_core.research_journal.checkpoint_db",return_value=path),patch("personal_core.research_journal.local_checkpoints",return_value=cp):
                first=await journal_search(provider,"research-demo",1,"test")
                self.assertTrue(first["saved"])
                again=await journal_search(provider,"research-demo",1,"test")
                self.assertEqual(again["status"],"existing")
                self.assertEqual(again["record"]["results"][0]["url"],"https://example.org")
                provider.search.assert_awaited_once()

    async def test_cooldown_does_not_consume_journal_slot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.db";cp=Checkpoints(Store(path))
            cp.register("research-demo","Example",confirmed=True)
            cp.save("research-demo",0,"active",json.dumps({"kind":"research_v1","goal":"Test","findings":"","sources":[],"pending":"Next","stop_reason":"in_progress"}),"Next")
            provider=Mock(status=Mock(return_value={"configured":True,"in_flight":False,"cooldown_seconds":60}),search=AsyncMock())
            with patch("personal_core.research_journal.checkpoint_db",return_value=path),patch("personal_core.research_journal.local_checkpoints",return_value=cp):
                result=await journal_search(provider,"research-demo",1,"test")
                self.assertEqual(result["status"],"provider_cooldown")
                self.assertEqual(result["retry_after_secs"],60)
                provider.search.assert_not_called()
                from personal_core.research_journal import ResearchJournal
                self.assertEqual(ResearchJournal(cp).page("research-demo")["records"],[])
