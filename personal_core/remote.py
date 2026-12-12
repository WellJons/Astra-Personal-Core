"""Client for the authenticated loopback memory API; use an SSH tunnel."""
import json
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class RemoteMemory:
    def __init__(self,token,port=8765):
        if not isinstance(token,str) or not token.isascii() or len(token)<32: raise ValueError("Invalid token")
        if type(port) is not int or not 1<=port<=65535: raise ValueError("Invalid port")
        self.token=token
        self.base=f"http://127.0.0.1:{port}/v1/"
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
    def call(self,action,data):
        if action not in ("remember","search","forget"): raise ValueError("Invalid action")
        req=Request(self.base+action,data=json.dumps(data,ensure_ascii=False).encode("utf-8"),headers={"Content-Type":"application/json","Authorization":"Bearer "+self.token},method="POST")
        with self.opener.open(req,timeout=15) as response:
            raw=response.read(8388609)
            if len(raw)>8388608: raise ValueError("Response too large")
            return json.loads(raw)
    def remember(self,kind,body): return self.call("remember",{"kind":kind,"body":body})
    def search(self,query): return self.call("search",{"query":query})
    def forget(self,ident): return self.call("forget",{"id":ident})
