"""Operator-owned profile. Only enumerated, non-secret preferences leave the PC."""
import argparse
import json
import os
import uuid
from pathlib import Path

OPTIONS = {
    "language": ("ru", "en", "auto"),
    "work_continuation": ("same_turn", "checkpoint_first"),
    "tone": ("friendly", "neutral", "technical"),
    "detail": ("concise", "balanced", "detailed"),
    "commands": ("single_line", "normal"),
    "initiative": ("suggest", "on_request"),
    "diagnostics": ("off", "on"),
}
DEFAULTS = {"language":"ru","tone":"friendly","detail":"balanced","commands":"single_line","initiative":"suggest","work_continuation":"same_turn","diagnostics":"off"}

def config_dir():
    if os.name=="nt":
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()/"AppData"/"Local")))/"AstraPersonalCore"
    return Path.home()/".astra-core"

def profile_path():
    return config_dir()/"profile.json"

def load(path=None):
    path=Path(path) if path is not None else profile_path()
    if not path.exists(): return DEFAULTS.copy()
    if path.is_symlink() or path.stat().st_size>8192: raise ValueError("Invalid profile file")
    values=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(values,dict) or set(values)-set(OPTIONS): raise ValueError("Unknown preference")
    for key,value in values.items():
        if not isinstance(value,str) or value not in OPTIONS[key]: raise ValueError("Invalid preference value")
    return DEFAULTS | values

def save(path, values):
    path=Path(path)
    if set(values)!=set(OPTIONS) or any(values[k] not in OPTIONS[k] for k in OPTIONS):
        raise ValueError("Invalid profile")
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    try:
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(values,f,indent=2); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def public_preferences(path=None):
    return {k:v for k,v in load(path).items() if k not in ("diagnostics","tone")}

def main():
    p=argparse.ArgumentParser(description="Edit non-secret profile locally; no cloud requests.")
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("show")
    s=sub.add_parser("set")
    s.add_argument("key",choices=OPTIONS)
    s.add_argument("value")
    s.add_argument("--reset",action="store_true",help=argparse.SUPPRESS)
    sub.add_parser("reset")
    a=p.parse_args()
    path=profile_path()
    if a.action=="reset":
        save(path,DEFAULTS.copy())
    elif a.action=="set":
        if a.value not in OPTIONS[a.key]: p.error("Allowed values: "+", ".join(OPTIONS[a.key]))
        values=load(path); values[a.key]=a.value; save(path,values)
    print(json.dumps(load(path),indent=2))

if __name__=="__main__": main()
