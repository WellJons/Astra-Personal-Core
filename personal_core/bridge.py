"""Conservative adapter for existing Edward file bridge; synthetic probe only."""
import json
import os
import re
import time
import uuid
from pathlib import Path

PROBE="Reply with exactly ASTRA_PERSONAL_CORE_OK. This is a synthetic connectivity test."
ID=re.compile(r"apc-[0-9a-f]{32}\Z")

class Bridge:
    def __init__(self,root):
        self.root=Path(root).expanduser()
    def health(self):
        path=self.root/"ready.json"
        if not path.is_file() or path.is_symlink(): return {"status":"offline","isolated_context":False}
        try:
            row=json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(row,dict) or type(row.get("time")) not in (int,float) or type(row.get("pid")) is not int or row.get("status") not in ("ready","error"):
                raise ValueError("heartbeat")
            age=time.time()-row["time"]
            status="stale" if not -30<=age<=15 else ("connected" if row["status"]=="ready" else "error")
            return {"status":status,"isolated_context":False,"protocol_version":row.get("version"),"busy":row.get("busy")}
        except (ValueError,OSError):
            return {"status":"invalid","isolated_context":False}
    def probe(self,allow_credit_use=False):
        if not allow_credit_use: raise PermissionError("Explicit credit consent required")
        health=self.health()
        if health["status"]!="connected" or health.get("busy") is True: raise RuntimeError("Bridge not ready")
        ident="apc-"+uuid.uuid4().hex
        # The existing plugin owns inbox/processing/outbox. Keep our markers separate.
        for folder in ("apc-requests","inbox"):
            (self.root/folder).mkdir(exist_ok=True)
        marker=self.root/"apc-requests"/(ident+".json")
        with marker.open("x",encoding="utf-8") as f:
            json.dump({"id":ident,"kind":"synthetic"},f)
            f.flush(); os.fsync(f.fileno())
        tmp=self.root/(ident+".tmp")
        try:
            with tmp.open("x",encoding="utf-8") as f:
                json.dump({"id":ident,"prompt":PROBE},f)
                f.flush(); os.fsync(f.fileno())
            os.replace(tmp,self.root/"inbox"/(ident+".json"))
        finally:
            tmp.unlink(missing_ok=True)
        return {"id":ident,"state":"queued","isolated_context":False}
    def result(self,ident):
        if not ID.fullmatch(ident): raise ValueError("Invalid probe ID")
        if not (self.root/"apc-requests"/(ident+".json")).is_file(): raise KeyError("Unknown probe")
        for folder in ("outbox","processing","inbox"):
            path=self.root/folder/(ident+".json")
            if path.is_file():
                if folder!="outbox": return {"id":ident,"state":folder}
                try:
                    row=json.loads(path.read_text(encoding="utf-8-sig"))
                    if not isinstance(row,dict) or row.get("id")!=ident: raise ValueError("identity")
                    ok=row.get("status")=="success" and isinstance(row.get("text"),str) and row["text"].strip()=="ASTRA_PERSONAL_CORE_OK"
                    return {"id":ident,"state":"verified" if ok else "unverified"}
                except (ValueError,OSError):
                    return {"id":ident,"state":"invalid"}
        return {"id":ident,"state":"uncertain","retry_automatically":False}
