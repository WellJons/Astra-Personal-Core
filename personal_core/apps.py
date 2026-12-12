"""Operator-owned Windows application allowlist, exact binary identity, no arguments."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path
import ctypes
from .store import Store
from .profile import config_dir

NAME=re.compile(r"[a-z][a-z0-9-]{1,47}\Z")
# Disallow obvious shells, interpreters, installers and system brokers. Not a sandbox.
BLOCKED={"cmd.exe","powershell.exe","pwsh.exe","wscript.exe","cscript.exe","mshta.exe","rundll32.exe","regsvr32.exe","msiexec.exe","schtasks.exe","runas.exe","python.exe","pythonw.exe","py.exe","bash.exe","wsl.exe","ssh.exe","curl.exe","certutil.exe","reg.exe","sc.exe","net.exe","taskkill.exe","wmic.exe","wt.exe","explorer.exe","conhost.exe","node.exe","java.exe","javaw.exe"}
def validate_name(name):
    if not isinstance(name,str) or not NAME.fullmatch(name): raise ValueError("Invalid app alias")
def enumerate_registered_processes(names):
    """Query image paths only for process names in the owner's app allowlist."""
    if sys.platform != "win32":
        return {"status":"unsupported","processes":[],"unverified":[]}
    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize",ctypes.c_ulong),("cntUsage",ctypes.c_ulong),
            ("th32ProcessID",ctypes.c_ulong),("th32DefaultHeapID",ctypes.c_size_t),
            ("th32ModuleID",ctypes.c_ulong),("cntThreads",ctypes.c_ulong),
            ("th32ParentProcessID",ctypes.c_ulong),("pcPriClassBase",ctypes.c_long),
            ("dwFlags",ctypes.c_ulong),("szExeFile",ctypes.c_wchar*260)
        ]
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    snapshot=kernel.CreateToolhelp32Snapshot
    snapshot.argtypes=[ctypes.c_ulong,ctypes.c_ulong]
    snapshot.restype=ctypes.c_void_p
    first=kernel.Process32FirstW
    first.argtypes=[ctypes.c_void_p,ctypes.POINTER(PROCESSENTRY32W)]
    first.restype=ctypes.c_int
    nxt=kernel.Process32NextW
    nxt.argtypes=[ctypes.c_void_p,ctypes.POINTER(PROCESSENTRY32W)]
    nxt.restype=ctypes.c_int
    open_process=kernel.OpenProcess
    open_process.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    open_process.restype=ctypes.c_void_p
    query=kernel.QueryFullProcessImageNameW
    query.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_ulong)]
    query.restype=ctypes.c_int
    close=kernel.CloseHandle
    close.argtypes=[ctypes.c_void_p]
    close.restype=ctypes.c_int
    wanted={name.casefold() for name in names}
    handle=snapshot(0x00000002,0)
    if handle in (None,0,ctypes.c_void_p(-1).value):
        return {"status":"unavailable","error":"process_snapshot_failed","processes":[],"unverified":[]}
    processes=[]
    unverified=[]
    try:
        entry=PROCESSENTRY32W()
        entry.dwSize=ctypes.sizeof(entry)
        ok=first(handle,ctypes.byref(entry))
        if not ok:
            return {"status":"unavailable","error":"process_enumeration_failed","processes":[],"unverified":[]}
        while ok:
            if entry.szExeFile.casefold() in wanted:
                pid=int(entry.th32ProcessID)
                proc=open_process(0x1000,0,pid)
                if not proc:
                    unverified.append({"pid":pid,"name":entry.szExeFile})
                else:
                    try:
                        buffer=ctypes.create_unicode_buffer(32768)
                        size=ctypes.c_ulong(len(buffer))
                        if query(proc,0,buffer,ctypes.byref(size)):
                            processes.append({"pid":pid,"path":buffer.value})
                        else:
                            unverified.append({"pid":pid,"name":entry.szExeFile})
                    finally:
                        close(proc)
            ok=nxt(handle,ctypes.byref(entry))
        if ctypes.get_last_error()!=18:
            return {"status":"unavailable","error":"process_enumeration_incomplete","processes":[],"unverified":[]}
    finally:
        close(handle)
    return {"status":"ok","processes":processes,"unverified":unverified}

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
    def catalog(self):
        with self.store.connect() as db:
            rows=db.execute("SELECT alias FROM launch_apps ORDER BY alias LIMIT 201").fetchall()
            pending=db.execute("SELECT alias,COUNT(*) AS count FROM launch_requests WHERE state='pending' AND expires>? GROUP BY alias",(int(time.time()),)).fetchall()
        counts={row["alias"]:row["count"] for row in pending}
        return {"status":"ok","apps":[{"alias":row["alias"],"pending_launches":counts.get(row["alias"],0)} for row in rows[:200]],
                "truncated":len(rows)>200,"process_scan":False,"starts_processes":False}

    def refresh(self,alias,*,confirmed=False):
        if confirmed is not True:raise PermissionError("Explicit owner request required")
        validate_name(alias)
        with self.store.connect() as db:
            row=db.execute("SELECT path,hash FROM launch_apps WHERE alias=?",(alias,)).fetchone()
        if row is None:return {"status":"not_found","refreshed":False}
        path,sha=identity(row["path"])
        if path!=row["path"]:return {"status":"path_changed","refreshed":False}
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current=db.execute("SELECT path,hash FROM launch_apps WHERE alias=?",(alias,)).fetchone()
            if current is None or tuple(current)!=tuple(row):
                return {"status":"registration_changed","refreshed":False}
            if sha==row["hash"]:return {"status":"unchanged","refreshed":False,"revoked":0}
            db.execute("UPDATE launch_apps SET hash=? WHERE alias=?",(sha,alias))
            revoked=db.execute("UPDATE launch_requests SET state='revoked' WHERE alias=? AND state='pending'",(alias,)).rowcount
        return {"status":"refreshed","refreshed":True,"alias":alias,"revoked":revoked,"started":False}

    def status(self,*,processes=None,platform=None,alias=""):
        platform=sys.platform if platform is None else platform
        if platform!="win32":
            return {"status":"unsupported","apps":[],"process_scan":False}
        if alias:
            validate_name(alias)
            with self.store.connect() as db:
                registered=[dict(row) for row in db.execute("SELECT alias,path,hash FROM launch_apps WHERE alias=?",(alias,))]
            if not registered:return {"status":"unknown_alias","apps":[],"process_scan":False}
        else:registered=self.list()
        if not registered:
            return {"status":"empty","apps":[],"process_scan":True}
        names={Path(row["path"]).name.casefold() for row in registered}
        observed=enumerate_registered_processes(names) if processes is None else processes
        if not isinstance(observed,dict) or observed.get("status")!="ok":
            return {"status":"unavailable","apps":[{"alias":r["alias"],"status":"unknown","pids":[]} for r in registered],"process_scan":False}
        by_name={}
        for item in observed.get("processes",[]):
            try:
                path=str(Path(item["path"]).resolve(strict=False))
                by_name.setdefault(Path(path).name.casefold(),[]).append((int(item["pid"]),path))
            except (KeyError,TypeError,ValueError,OSError):
                continue
        uncertain={}
        for item in observed.get("unverified",[]):
            try:
                uncertain.setdefault(str(item["name"]).casefold(),[]).append(int(item["pid"]))
            except (KeyError,TypeError,ValueError):
                continue
        result=[]
        for row in registered:
            expected=Path(row["path"])
            try:
                current_path,current_hash=identity(row["path"])
                changed=current_path.casefold()!=row["path"].casefold() or current_hash!=row["hash"]
            except (OSError,ValueError):
                changed=True
            matches=[(pid,path) for pid,path in by_name.get(expected.name.casefold(),[]) if path.casefold()==row["path"].casefold()]
            uncertain_pids=uncertain.get(expected.name.casefold(),[])
            if matches:
                state="binary_changed" if changed else "running"
            elif uncertain_pids:
                state="running_unverified"
            else:
                state="binary_changed" if changed else "not_running"
            result.append({"alias":row["alias"],"status":state,
                           "pids":[pid for pid,_ in matches] or uncertain_pids[:10],
                           "process_count":len(matches)+len(uncertain_pids),
                           "path_verified":bool(matches) and not changed})
        return {"status":"ok","apps":result,"process_scan":True,
                "scope":"registered_apps_only","captures_window_titles":False,
                "captures_command_lines":False,"starts_or_stops_processes":False}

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

def app_status(alias=""):
    path=config_dir()/"apps.sqlite3"
    if not path.is_file():
        return {"status":"not_configured","apps":[],"process_scan":False}
    return app_store().status(alias=alias)

def app_catalog():
    if not (config_dir()/"apps.sqlite3").is_file():return {"status":"not_configured","apps":[],"process_scan":False}
    return app_store().catalog()

def refresh_app(alias,*,confirmed=False):
    if confirmed is not True:return {"status":"explicit_request_required","refreshed":False}
    if not (config_dir()/"apps.sqlite3").is_file():return {"status":"not_configured","refreshed":False}
    return app_store().refresh(alias,confirmed=True)

def register_app(alias,path,*,confirmed=False):
    if confirmed is not True:
        return {"status":"explicit_request_required","registered":False}
    try:
        result=app_store().add(alias,path,confirmed=True)
    except sqlite3.IntegrityError:
        return {"status":"already_registered","alias":alias,"registered":False}
    return {"status":"registered","alias":result["alias"],"binary_verified":True,
            "launch_requested":False}

def unregister_app(alias,*,confirmed=False):
    if confirmed is not True:
        return {"status":"explicit_request_required","removed":False}
    path=config_dir()/"apps.sqlite3"
    if not path.is_file():
        return {"status":"not_configured","removed":False}
    removed=app_store().remove(alias)
    return {"status":"removed" if removed else "not_found","removed":removed,
            "pending_launches_revoked":removed}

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
