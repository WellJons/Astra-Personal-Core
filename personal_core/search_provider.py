"""Optional native Brave Search adapter. No custom cache, retries, or arbitrary HTTP targets."""
import asyncio
import json
import re
import time
import math
import urllib.error
import urllib.parse
import urllib.request
from astra_plugin_sdk import WebSearchResponse, WebSearchHit, WebSearchErrorCode

API="https://api.search.brave.com/res/v1/web/search"
FRESHNESS={"day":"pd","week":"pw","month":"pm","year":"py"}
MAX_RESPONSE=2*1024*1024
def refuse(code,message,retry=0):
    return WebSearchResponse.refuse(code,message,retry_after_secs=retry)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,"Redirect refused",headers,fp)

def parameters(request):
    query=request.query
    if not isinstance(query,str) or not query.strip() or len(query)>400 or any(ord(c)<32 for c in query):
        raise ValueError("Invalid query")
    if type(request.count) is not int or not 1<=request.count<=10: raise ValueError("Invalid count")
    result={"q":query,"count":request.count,"result_filter":"web","text_decorations":"false","safesearch":"moderate"}
    if request.freshness in FRESHNESS: result["freshness"]=FRESHNESS[request.freshness]
    if isinstance(request.country,str) and re.fullmatch(r"[A-Z]{2}",request.country): result["country"]=request.country
    if isinstance(request.language,str) and re.fullmatch(r"[a-z]{2}",request.language): result["search_lang"]=request.language
    return result

def call_api(key,request):
    params=parameters(request)
    req=urllib.request.Request(API+"?"+urllib.parse.urlencode(params),headers={"Accept":"application/json","X-Subscription-Token":key,"User-Agent":"Astra-Personal-Core/0.21"})
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(req,timeout=8) as response:
        payload=response.read(MAX_RESPONSE+1)
        if len(payload)>MAX_RESPONSE:raise ValueError("Oversized response")
        return json.loads(payload)

def safe_hits(body,count):
    if not isinstance(body,dict):raise ValueError("Malformed response")
    web=body.get("web")
    if web is None:
        if not isinstance(body.get("query"),dict):raise ValueError("Malformed response")
        return []
    if not isinstance(web,dict) or not isinstance(web.get("results"),list):raise ValueError("Malformed results")
    hits=[];seen=set()
    for row in web["results"][:50]:
        if not isinstance(row,dict):continue
        title,url,snippet=row.get("title"),row.get("url"),row.get("description","")
        if not isinstance(title,str) or not title.strip() or not isinstance(url,str) or len(url)>2048 or any(c.isspace() or ord(c)<32 for c in url):continue
        try:
            u=urllib.parse.urlsplit(url)
            port=u.port
            if u.scheme not in ("http","https") or not u.hostname or u.username is not None or u.password is not None:continue
        except ValueError:continue
        if url in seen:continue
        seen.add(url)
        hits.append(WebSearchHit(title=title[:300],url=url,snippet=snippet[:1200] if isinstance(snippet,str) else ""))
        if len(hits)>=count:break
    return hits

def http_failure(error):
    code=error.code
    if code in (401,403):return refuse(WebSearchErrorCode.AUTH,"Brave rejected the API credentials")
    if code==402:return refuse(WebSearchErrorCode.QUOTA,"Brave plan allowance is unavailable")
    if code==429:
        value=(error.headers or {}).get("Retry-After","")
        retry=min(900,int(value)) if isinstance(value,str) and re.fullmatch(r"[0-9]{1,6}",value) else 0
        return refuse(WebSearchErrorCode.RATE_LIMITED,"Brave rate limit reached",retry)
    return refuse(WebSearchErrorCode.UNAVAILABLE,"Brave HTTP request failed")

class SearchProvider:
    def __init__(self,call=call_api,clock=time.monotonic):
        self.call=call
        self.clock=clock
        self.cooldown_until=0.0
        self.cooldown_code=None
        self.auth_refused=False
        self.key=""
        self.enabled=False
        self.generation=0
        self.pending=None
        self.closed=False
    def configure(self,config):
        enabled=isinstance(config,dict) and config.get("brave_search_enabled") is True
        key=config.get("brave_api_key","") if enabled else ""
        key=key.strip() if isinstance(key,str) else ""
        if len(key)>512 or any(ord(c)<33 or ord(c)>126 for c in key):key=""
        if (enabled,key)!=(self.enabled,self.key):
            self.generation+=1
            self.cooldown_until=0.0
            self.cooldown_code=None
            self.auth_refused=False
        self.enabled=enabled;self.key=key
    def status(self):
        return {"provider":"brave","enabled":self.enabled,"configured":self.enabled and bool(self.key),"in_flight":self.pending is not None and not self.pending.done(),"auto_retry":False,"cooldown_seconds":max(0,math.ceil(self.cooldown_until-self.clock())),"auth_refused":self.auth_refused}
    async def search(self,request):
        if self.closed or not self.enabled or not self.key:
            return refuse(WebSearchErrorCode.NOT_CONFIGURED,"Enable Brave and enter your API key in plugin settings")
        if self.auth_refused:
            return refuse(WebSearchErrorCode.AUTH,"Brave credentials were refused; update provider settings")
        remaining=max(0,math.ceil(self.cooldown_until-self.clock()))
        if remaining and self.cooldown_code:
            return refuse(self.cooldown_code,"Brave cooldown is active",remaining)
        if self.pending is not None and not self.pending.done():
            return refuse(WebSearchErrorCode.UNAVAILABLE,"Previous search is still finishing")
        generation=self.generation
        task=asyncio.create_task(asyncio.to_thread(self.call,self.key,request))
        self.pending=task
        # A timed-out worker may still be unwinding; do not start another until it finishes.
        def consume(done):
            if not done.cancelled():done.exception()
        task.add_done_callback(consume)
        try:
            body=await asyncio.wait_for(asyncio.shield(task),timeout=11)
            if self.closed or generation!=self.generation:return refuse(WebSearchErrorCode.NOT_CONFIGURED,"Provider settings changed")
            return safe_hits(body,request.count)
        except urllib.error.HTTPError as error:
            if generation!=self.generation or self.closed:return refuse(WebSearchErrorCode.NOT_CONFIGURED,"Provider settings changed")
            answer=http_failure(error)
            if answer.error_code==WebSearchErrorCode.AUTH:self.auth_refused=True
            elif answer.error_code in (WebSearchErrorCode.QUOTA,WebSearchErrorCode.RATE_LIMITED):
                self.cooldown_code=answer.error_code
                wait=answer.retry_after_secs or (900 if answer.error_code==WebSearchErrorCode.QUOTA else 10)
                self.cooldown_until=self.clock()+wait
            return answer
        except (OSError,ValueError,TypeError,AttributeError,RuntimeError):
            return refuse(WebSearchErrorCode.UNAVAILABLE,"Brave search timed out or returned an invalid response")
    async def close(self):
        self.closed=True;self.enabled=False;self.key="";self.generation+=1
        if self.pending and not self.pending.done():
            self.pending.cancel()
            await asyncio.gather(self.pending,return_exceptions=True)
