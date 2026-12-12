import platform
import shutil
import sys
from pathlib import Path

def system_info():
    return {"os":platform.system(),"release":platform.release(),"architecture":platform.machine(),"python":platform.python_version()}

def disk_info():
    usage=shutil.disk_usage(Path.home())
    return {"total_bytes":usage.total,"free_bytes":usage.free,"used_bytes":usage.used}

TOOLS={"system.info":system_info,"system.disk":disk_info}

def run(store,scope,name):
    if name not in TOOLS:
        raise PermissionError("Unknown or unapproved tool")
    ident=store.enqueue(scope,name)
    store.transition(scope,ident,"queued","running")
    try:
        result=TOOLS[name]()
    except Exception as exc:
        store.transition(scope,ident,"running","failed",{"error_type":type(exc).__name__})
    else:
        store.transition(scope,ident,"running","succeeded",result)
    return store.task(scope,ident)
