"""Loopback-only memory API, intended for a private SSH tunnel."""
import argparse
import hmac
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .store import Store, SCOPES

MAX_BODY=96000

def create_tokens(path):
    path=Path(path).expanduser()
    path.parent.mkdir(parents=True,exist_ok=True)
    import os
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        json.dump({scope:secrets.token_urlsafe(32) for scope in SCOPES},f)
    return path

def load_tokens(path):
    data=json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    if not isinstance(data,dict) or set(data)!=set(SCOPES) or any(not isinstance(t,str) or not t.isascii() or len(t)<32 for t in data.values()) or len(set(data.values()))!=len(SCOPES):
        raise ValueError("Invalid scope tokens")
    return data

def make_server(store,tokens,port=8765):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
        def log_message(self,*args):
            pass
        def respond(self,status,payload):
            body=json.dumps(payload,ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_POST(self):
            auth=self.headers.get("Authorization","")
            if not auth.startswith("Bearer ") or not auth.isascii() or len(auth)>512:
                self.respond(401,{"error":"unauthorized"}); return
            supplied=auth[7:]
            scope=None
            for key,token in tokens.items():
                if hmac.compare_digest(supplied,token): scope=key
            if scope is None:
                self.respond(401,{"error":"unauthorized"}); return
            if self.path not in ("/v1/remember","/v1/search","/v1/forget"):
                self.respond(404,{"error":"not found"}); return
            try:
                if self.headers.get("Transfer-Encoding") is not None: raise ValueError()
                if self.headers.get_content_type()!="application/json": raise ValueError()
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=MAX_BODY: raise ValueError()
                raw=self.rfile.read(size)
                if len(raw)!=size: raise ValueError()
                data=json.loads(raw)
                if not isinstance(data,dict): raise ValueError()
                # Scope is derived from the token, never supplied by a caller.
                if self.path=="/v1/remember" and set(data)=={"kind","body"}:
                    result={"id":store.remember(scope,data["kind"],data["body"])}
                elif self.path=="/v1/search" and set(data)=={"query"}:
                    result={"items":store.search(scope,data["query"])}
                elif self.path=="/v1/forget" and set(data)=={"id"} and type(data["id"]) is int:
                    result={"deleted":store.forget(scope,data["id"])}
                else: raise ValueError()
            except (ValueError,TypeError):
                self.respond(400,{"error":"invalid request"}); return
            except Exception:
                self.respond(500,{"error":"internal error"}); return
            self.respond(200,result)
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokens",required=True)
    p.add_argument("--db")
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--init-tokens",action="store_true")
    a=p.parse_args()
    if a.init_tokens:
        create_tokens(a.tokens)
        print("Token file created; keep it private.")
        return
    if not a.db: p.error("--db required")
    with make_server(Store(a.db),load_tokens(a.tokens),a.port) as server:
        print("Listening on loopback only",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=="__main__": main()
