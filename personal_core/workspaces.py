"""Operator-owned workspace catalog and bounded local text preview."""
import argparse
import json
import os
import re
import stat
from pathlib import Path, PureWindowsPath
from .store import Store,SCOPES,validate_scope

NAME=re.compile(r"[a-z][a-z0-9-]{1,47}\Z")
TEXT_EXT={".txt",".md",".rst",".csv",".json",".yaml",".yml",".toml",".py",".ps1",".sh",".js",".ts",".cs",".html",".css",".xml",".log"}
MAX_BYTES=64000
BLOCKED={".git",".ssh",".gnupg",".aws",".astra-core",".venv","node_modules","__pycache__"}
def safe_name(name):
    if not isinstance(name,str) or not NAME.fullmatch(name): raise ValueError("Invalid workspace name")
def unsafe_part(p):
    low=p.casefold()
    return low in BLOCKED or low.startswith(".env") or low in {"credentials","secrets","tokens.json","id_rsa","id_ed25519"} or low.endswith((".pem",".key",".pfx",".sqlite",".sqlite3",".db"))
def linklike(path):
    s=path.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0))
def relative_parts(value):
    if not isinstance(value,str) or not value or len(value)>1024 or "\x00" in value or "\\" in value or ":" in value:
        raise ValueError("Use a relative path with forward slashes")
    if PureWindowsPath(value).is_absolute() or value.startswith("/"): raise ValueError("Absolute path forbidden")
    parts=value.split("/")
    if any(p in ("",".","..") or unsafe_part(p) for p in parts): raise ValueError("Disallowed path")
    return parts

class Workspaces:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS workspaces(
            scope TEXT NOT NULL,name TEXT NOT NULL,root TEXT NOT NULL,kind TEXT NOT NULL,
            PRIMARY KEY(scope,name))""")
    def add(self,scope,name,root,kind="files"):
        validate_scope(scope); safe_name(name)
        if kind not in ("files","project"): raise ValueError("Invalid workspace kind")
        p=Path(root).expanduser().absolute()
        if linklike(p) or not p.is_dir(): raise ValueError("Select an existing real directory")
        p=p.resolve(strict=True)
        if p==Path(p.anchor) or p==Path.home().resolve(): raise ValueError("Select a specific folder, not the entire disk or home")
        if any(unsafe_part(x) for x in p.parts[1:]): raise ValueError("Disallowed root")
        with self.store.connect() as db:
            db.execute("INSERT INTO workspaces(scope,name,root,kind) VALUES(?,?,?,?)",(scope,name,str(p),kind))
    def list(self,scope):
        validate_scope(scope)
        with self.store.connect() as db:
            return [dict(r) for r in db.execute("SELECT name,root,kind FROM workspaces WHERE scope=? ORDER BY name LIMIT 200",(scope,))]
    def remove(self,scope,name):
        validate_scope(scope); safe_name(name)
        with self.store.connect() as db:
            return db.execute("DELETE FROM workspaces WHERE scope=? AND name=?",(scope,name)).rowcount==1
    def root(self,scope,name):
        validate_scope(scope); safe_name(name)
        with self.store.connect() as db:
            r=db.execute("SELECT root FROM workspaces WHERE scope=? AND name=?",(scope,name)).fetchone()
        if r is None: raise KeyError("Unknown workspace")
        p=Path(r["root"])
        if linklike(p) or p.resolve(strict=True)!=p or not p.is_dir(): raise ValueError("Workspace changed")
        return p
    def resolve(self,scope,name,relative):
        root=self.root(scope,name); path=root
        for part in relative_parts(relative):
            path=path/part
            if linklike(path): raise ValueError("Links and reparse points are excluded")
        if not path.resolve(strict=True).is_relative_to(root): raise ValueError("Outside workspace")
        return path
    def scan(self,scope,name,query=""):
        if not isinstance(query,str) or len(query)>200: raise ValueError("Invalid query")
        root=self.root(scope,name)
        found=[]; visited=0; truncated=False; stack=[(root,0)]
        while stack and len(found)<100 and visited<5000:
            folder,depth=stack.pop()
            try:
                with os.scandir(folder) as entries:
                    for e in entries:
                        visited+=1
                        if visited>5000 or len(found)>=100: truncated=True; break
                        p=Path(e.path)
                        try:
                            if unsafe_part(e.name) or linklike(p): continue
                            if e.is_dir(follow_symlinks=False):
                                if depth<5: stack.append((p,depth+1))
                                else: truncated=True
                            elif e.is_file(follow_symlinks=False) and p.suffix.casefold() in TEXT_EXT:
                                rel=p.relative_to(root).as_posix()
                                if query.casefold() in rel.casefold():
                                    found.append({"path":rel,"bytes":e.stat(follow_symlinks=False).st_size})
                        except OSError: truncated=True
            except OSError: truncated=True
        return {"items":sorted(found,key=lambda r:r["path"].casefold()),"truncated":truncated or bool(stack),"local_only":True}
    def preview(self,scope,name,relative):
        path=self.resolve(scope,name,relative)
        if path.suffix.casefold() not in TEXT_EXT or not path.is_file(): raise ValueError("Only ordinary text files")
        with path.open("rb") as f: data=f.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES: raise ValueError("File exceeds preview limit")
        if b"\x00" in data: raise ValueError("Not a UTF-8 text file")
        return {"path":relative,"text":data.decode("utf-8-sig"),"local_only":True}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--db",required=True)
    s=p.add_subparsers(dest="action",required=True)
    for action in ("add","list","remove","scan","preview"):
        a=s.add_parser(action); a.add_argument("scope",choices=SCOPES)
        if action!="list": a.add_argument("name")
        if action=="add": a.add_argument("root"); a.add_argument("--kind",choices=("files","project"),default="files")
        if action=="scan": a.add_argument("--query",default="")
        if action=="preview": a.add_argument("relative")
    a=p.parse_args(); w=Workspaces(Store(a.db))
    if a.action=="add": w.add(a.scope,a.name,a.root,a.kind); result={"added":True}
    elif a.action=="list": result=w.list(a.scope)
    elif a.action=="remove": result={"removed":w.remove(a.scope,a.name)}
    elif a.action=="scan": result=w.scan(a.scope,a.name,a.query)
    else: result=w.preview(a.scope,a.name,a.relative)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
