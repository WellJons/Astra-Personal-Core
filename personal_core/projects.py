"""Local read-only Git summary for explicitly registered, trusted repositories."""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from .store import Store,SCOPES
from .workspaces import Workspaces

def git_summary(workspaces,scope,name):
    root=workspaces.root(scope,name)
    entry=next((x for x in workspaces.list(scope) if x["name"]==name),None)
    if entry is None or entry["kind"]!="project": raise ValueError("Register as a project first")
    if not (root/".git").exists(): return {"status":"not_repository"}
    git=shutil.which("git")
    if not git: return {"status":"git_unavailable"}
    # Only trusted local repositories. No network, hooks, status refresh, diff or remote URLs.
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0",GIT_TERMINAL_PROMPT="0",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS="1",GIT_PAGER="cat")
    def call(args):
        p=subprocess.run([git,"--no-pager","-c","core.fsmonitor=false","-C",str(root),*args],capture_output=True,timeout=8,check=False,env=env,shell=False)
        if p.returncode!=0: return None
        return p.stdout[:4096].decode("utf-8",errors="replace").strip()
    try:
        top=call(["rev-parse","--show-toplevel"])
        if top is None or Path(top).resolve()!=root: return {"status":"not_repository"}
        branch=call(["symbolic-ref","--quiet","--short","HEAD"])
        head=call(["rev-parse","--verify","HEAD"])
        if head is None: return {"status":"unborn_or_unavailable","branch":branch,"local_only":True}
        if len(head) not in (40,64) or any(c not in "0123456789abcdef" for c in head): return {"status":"invalid_head"}
        # Metadata only; do not read commit messages, author emails or remotes.
        counts=call(["rev-list","--left-right","--count","HEAD...@{upstream}"])
        ahead=behind=None
        if counts:
            parts=counts.split()
            if len(parts)==2 and all(x.isascii() and x.isdigit() and len(x)<=10 for x in parts):
                ahead,behind=map(int,parts)
        return {"status":"ok","branch":branch,"detached":branch is None,"head":head,"ahead":ahead,"behind":behind,"upstream":"local_tracking_refs_only","working_tree":"not_checked","local_only":True}
    except (OSError,subprocess.TimeoutExpired): return {"status":"unavailable"}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--db",required=True)
    p.add_argument("scope",choices=SCOPES); p.add_argument("name")
    a=p.parse_args()
    print(json.dumps(git_summary(Workspaces(Store(a.db)),a.scope,a.name),ensure_ascii=False,indent=2))

if __name__=="__main__": main()
