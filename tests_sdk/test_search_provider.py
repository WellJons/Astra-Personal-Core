import unittest,urllib.error,asyncio
from unittest.mock import patch,Mock
from types import SimpleNamespace
from astra_plugin_sdk import WebSearchErrorCode
from astra_plugin_sdk.testing import Harness
from personal_core.astra_plugin import PersonalCorePlugin
from personal_core.search_provider import SearchProvider,parameters,safe_hits

def request(**changes):
    return SimpleNamespace(**({"query":"python","count":3,"freshness":"week","country":"DE","language":"de"}|changes))
def payload():
    return {"web":{"results":[{"title":"Documentation","url":"https://example.org/doc","description":"Example"},{"title":"Duplicate","url":"https://example.org/doc"},{"title":"Invalid","url":"file:///tmp/x"}]}}
class ProviderTest(unittest.IsolatedAsyncioTestCase):
    async def test_no_key(self):
        call=Mock();p=SearchProvider(call)
        self.assertEqual((await p.search(request())).error_code,WebSearchErrorCode.NOT_CONFIGURED)
        call.assert_not_called()
    async def test_results(self):
        call=Mock(return_value=payload());p=SearchProvider(call)
        p.configure({"brave_search_enabled":True,"brave_api_key":"test-key"})
        result=await p.search(request())
        self.assertEqual(len(result),1)
        self.assertEqual(result[0].url,"https://example.org/doc")
        self.assertNotIn("test-key",str(p.status()))
    async def test_error_mapping(self):
        for status,expected in ((401,"auth"),(403,"auth"),(402,"quota"),(429,"rate_limited"),(503,"unavailable")):
            p=SearchProvider(Mock(side_effect=urllib.error.HTTPError("https://example.org",status,"secret",{"Retry-After":"120"},None)))
            p.configure({"brave_search_enabled":True,"brave_api_key":"test-key"})
            r=await p.search(request())
            self.assertEqual(r.error_code,expected)
            self.assertNotIn("secret",r.error_message)
            if status==429:self.assertEqual(r.retry_after_secs,120)
    async def test_no_network_retry(self):
        call=Mock(side_effect=TimeoutError());p=SearchProvider(call)
        p.configure({"brave_search_enabled":True,"brave_api_key":"test-key"})
        self.assertEqual((await p.search(request())).error_code,"unavailable")
        call.assert_called_once()
    async def test_shared_cooldown(self):
        now=[100.0]
        call=Mock(side_effect=urllib.error.HTTPError("https://example.org",429,"private",{"Retry-After":"120"},None))
        p=SearchProvider(call,clock=lambda:now[0])
        p.configure({"brave_search_enabled":True,"brave_api_key":"test-key"})
        self.assertEqual((await p.search(request())).error_code,"rate_limited")
        self.assertEqual((await p.search(request(query="another"))).retry_after_secs,120)
        call.assert_called_once()
        now[0]+=121;call.side_effect=None;call.return_value=payload()
        self.assertEqual(len(await p.search(request())),1)
        self.assertEqual(call.call_count,2)
    async def test_auth_blocks_further_calls(self):
        call=Mock(side_effect=urllib.error.HTTPError("https://example.org",401,"private",{},None))
        p=SearchProvider(call)
        p.configure({"brave_search_enabled":True,"brave_api_key":"test-key"})
        await p.search(request())
        self.assertEqual((await p.search(request())).error_code,"auth")
        call.assert_called_once()
    def test_params(self):
        self.assertEqual(parameters(request())["freshness"],"pw")
        self.assertEqual(parameters(request())["country"],"DE")
        self.assertEqual(parameters(request())["search_lang"],"de")
        with self.assertRaises(ValueError):parameters(request(query=""))
    def test_empty_vs_invalid(self):
        self.assertEqual(safe_hits({"query":{"original":"test"}},3),[])
        with self.assertRaises(ValueError):safe_hits({},3)
class WireTest(unittest.TestCase):
    def test_wire_disabled(self):
        with Harness(PersonalCorePlugin()) as h:
            r=h.web_search("test",count=2)
            self.assertEqual(r.error_code,"not_configured")
    def test_wire_results(self):
        p=PersonalCorePlugin()
        p.search_provider.call=Mock(return_value=payload())
        with Harness(p).with_config({"brave_search_enabled":True,"brave_api_key":"synthetic-key"}) as h:
            r=h.web_search("test",count=2)
            self.assertEqual(len(r.hits),1)
            self.assertEqual(r.hits[0].title,"Documentation")
