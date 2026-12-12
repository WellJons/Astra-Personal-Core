"""Operator-owned Windows application allowlist, exact binary identity, no arguments."""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path
from .store import Store
from .profile import config_dir

NAME=re.compile(r"[a-z][a-z0-9-]{1,47}\Z")
# Disallow obvious shells, interpreters, installers and system brokers. Not a sandbox.
BLOCKED={"cmd.exe","powershell.exe","pwsh.exe","wscript.exe","cscript.exe","mshta.exe","rundll32.exe","regsvr32.exe","msiexec.exe","schtasks.exe","runas.exe","python.exe","pythonw.exe","py.exe","bash.exe","wsl.exe","ssh.exe","curl.exe","certutil.exe","reg.exe","sc.exe","net.exe","taskkill.exe","wmic.exe","wt.exe","explorer.exe","conhost.exe","node.exe","java.exe","javaw.exe"}
def validate_name(name):
    if not isinstance(name,str) or not NAME.fullmatch(name): raise ValueError("Invalid app alias")
def identity(path):
    p=Path(path).expanduser()
    if not p.is_absolute() or p.suffix.casefold()!=".exe" or p.name.casefold() in BLOCKED:
        raise ValueError("Choose a specific ordinary application executable")
    if str(p).startswith(("\\\\","//")): raise ValueError("Network executables not supported")
    for item in (p,*p.parents):
        s=item.lstat()
        if stat.S_ISLNK(s.st_mode) or bool(getattr(s,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0)):
            raise ValueError("Links and reparse points are excluded")
    resolved=p.resolve(strict=True)
    if not resolved.is_file(): raise ValueError("Not a file")
    digest=hashlib.sha256()
    with resolved.open("rb") as f:
        if f.read(2)!=b"MZ": raise ValueError("Not an executable")
        f.seek(0)
        for data in iter(lambda:f.read(1024*1024),b""): digest.update(data)
    return str(resolved),digest.hexdigest()

class Apps:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS launch_apps(alias TEXT PRIMARY KEY,path TEXT NOT NULL,hash TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS launch_requests(id TEXT PRIMARY KEY,alias TEXT NOT NULL,hash TEXT NOT NULL,state TEXT NOT NULL,expires INTEGER NOT NULL);
            """)
    def add(self,alias,path,*,confirmed=False):
        if not confirmed: raise PermissionError("Operator registration required")
        validate_name(alias); resolved,sha=identity(path)
        with self.store.connect() as db:
            db.execute("INSERT INTO launch_apps VALUES(?,?,?)",(alias,resolved,sha))
        return {"alias":alias,"path":resolved,"hash":sha}
    def list(self):
        with self.store.connect() as db:
            return [dict(r) for r in db.execute("SELECT alias,path,hash FROM launch_apps ORDER BY alias LIMIT 200")]
    def remove(self,alias):
        validate_name(alias)
        with self.store.connect() as db:
            db.execute("UPDATE launch_requests SET state='revoked' WHERE alias=? AND state='pending'",(alias,))
            return db.execute("DELETE FROM launch_apps WHERE alias=?",(alias,)).rowcount==1
    def request(self,alias):
        import uuid
        validate_name(alias)
        ident=uuid.uuid4().hex; now=int(time.time())
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT hash FROM launch_apps WHERE alias=?",(alias,)).fetchone()
            if row is None: return {"status":"unknown_alias"}
            db.execute("UPDATE launch_requests SET state='expired' WHERE state='pending' AND expires<=?",(now,))
            existing=db.execute("SELECT id,expires FROM launch_requests WHERE alias=? AND state='pending' AND hash=?",(alias,row["hash"])).fetchone()
            if existing: return {"status":"pending_operator","id":existing["id"],"expires":existing["expires"],"started":False}
            db.execute("INSERT INTO launch_requests VALUES(?,?,?,'pending',?)",(ident,alias,row["hash"],now+300))
        return {"status":"pending_operator","id":ident,"expires":now+300,"started":False}
    def pending(self):
        with self.store.connect() as db:
            return [dict(r) for r in db.execute("SELECT id,alias,expires FROM launch_requests WHERE state='pending' AND expires>? ORDER BY expires LIMIT 100",(int(time.time()),))]
    def approve(self,ident,*,confirmed=False):
        if not confirmed: raise PermissionError("Explicit local approval required")
        if sys.platform!="win32": raise RuntimeError("Windows only")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT r.alias,r.hash,a.path,a.hash AS current_hash FROM launch_requests r JOIN launch_apps a ON a.alias=r.alias WHERE r.id=? AND r.state='pending' AND r.expires>?",(ident,int(time.time()))).fetchone()
            if row is None or row["hash"]!=row["current_hash"]: raise PermissionError("Request unavailable")
            path,sha=identity(row["path"])
            if sha!=row["hash"] or path!=row["path"]: raise PermissionError("Executable changed; register again")
            db.execute("UPDATE launch_requests SET state='starting' WHERE id=?",(ident,))
        # Local user owns trusted binary and directory. No arguments or shell.
        try:
            proc=subprocess.Popen([path],cwd=str(Path(path).parent),shell=False,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            state="started"; pid=proc.pid
        except OSError:
            state="failed"; pid=None
        with self.store.connect() as db:
            db.execute("UPDATE launch_requests SET state=? WHERE id=? AND state='starting'",(state,ident))
        return {"status":state,"pid":pid,"window_verified":False}
    def reject(self,ident):
        with self.store.connect() as db:
            return db.execute("UPDATE launch_requests SET state='rejected' WHERE id=? AND state='pending'",(ident,)).rowcount==1

def app_store(): return Apps(Store(config_dir()/"apps.sqlite3"))

def request_launch(alias):
    path=config_dir()/"apps.sqlite3"
    if not path.is_file(): return {"status":"not_configured","started":False}
    return app_store().request(alias)

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="action",required=True)
    a=s.add_parser("add"); a.add_argument("alias"); a.add_argument("path"); a.add_argument("--confirm",action="store_true")
    for action in ("remove","request"):
        a=s.add_parser(action); a.add_argument("alias")
    for action in ("approve","reject"):
        a=s.add_parser(action); a.add_argument("id")
        if action=="approve": a.add_argument("--confirm",action="store_true")
    s.add_parser("list"); s.add_parser("pending")
    a=p.parse_args(); apps=app_store()
    if a.action=="add": r=apps.add(a.alias,a.path,confirmed=a.confirm)
    elif a.action=="list": r=apps.list()
    elif a.action=="pending": r=apps.pending()
    elif a.action=="remove": r={"removed":apps.remove(a.alias)}
    elif a.action=="request": r=apps.request(a.alias)
    elif a.action=="approve": r=apps.approve(a.id,confirmed=a.confirm)
    else: r={"rejected":apps.reject(a.id)}
    print(json.dumps(r,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
