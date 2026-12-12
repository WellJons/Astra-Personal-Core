"""Optional operator-installed Microsoft WinApp CLI reader. Never invokes UI actions."""
import json
import math
import shutil
import subprocess
import unicodedata

def available():
    return bool(shutil.which("winapp.exe"))

def text(value,limit=160):
    return "".join(c for c in value[:limit] if ord(c)>=32 and ord(c)!=127) if isinstance(value,str) else ""

def norm(value):
    return unicodedata.normalize("NFKC",value).casefold().replace("ё","е")

def project(payload,req):
    if not isinstance(payload,dict) or not isinstance(payload.get("windows"),list):
        return {"status":"backend_incompatible","controls":[]}
    windows=[w for w in payload["windows"] if isinstance(w,dict) and str(w.get("hwnd"))==req["hwnd"]]
    if len(windows)!=1 or not isinstance(windows[0].get("elements"),list):
        return {"status":"window_unavailable","controls":[]}
    result=[];visited=0
    stack=[(x,"") for x in reversed(windows[0]["elements"])]
    limited=False
    while stack and visited<800 and len(result)<30:
        el,parent=stack.pop();visited+=1
        if not isinstance(el,dict) or el.get("isPassword") is True:continue
        name=text(el.get("name"));kind=el.get("type")
        selector=text(el.get("selector"),160)
        # Explicitly drop provider values, document text, properties and other fields.
        if kind in req["kinds"] and (req["include_offscreen"] or el.get("isOffscreen") is False):
            hay=norm(" ".join((name,selector,parent)))
            if all(t in hay for t in req["terms"]):
                nums=[el.get(k) for k in ("x","y","width","height")]
                bounds=None
                if all(type(n) in (int,float) and math.isfinite(n) and abs(n)<1e8 for n in nums):
                    x,y,w,h=nums
                    if w>0 and h>0 and el.get("isOffscreen") is False:
                        bounds={"left":x,"top":y,"right":x+w,"bottom":y+h}
                result.append({"name":name,"kind":kind,"selector":selector,"parent":parent,
                               "enabled":el.get("isEnabled") is True,"offscreen":el.get("isOffscreen"),
                               "bounds":bounds,"invokable":el.get("isInvokable") is True,"editable":el.get("isEditable") is True})
        children=el.get("children")
        if isinstance(children,list):
            if len(children)>800:limited=True
            stack.extend((child,name or parent) for child in reversed(children[:800]))
    # CLI inspect has its own depth and truncation limits. Never assert full coverage.
    return {"status":"partial","controls":result,"visited":visited,"limited":True,
            "backend":"winapp_cli","provider_values_returned":False,
            "note":"Only selected window's projected metadata. CLI selectors are not Astra native element IDs; resolve again with the native tool before acting."}

def read(req):
    exe=shutil.which("winapp.exe")
    if not exe:return {"status":"backend_missing","controls":[],"backend":"winapp_cli"}
    try:
        # Fixed, read-only command; no model-provided flags or arbitrary executable.
        result=subprocess.run([exe,"ui","inspect","-w",req["hwnd"],"--interactive","--depth","10","--json"],
                              capture_output=True,timeout=8,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),shell=False)
        if result.returncode or len(result.stdout)>2_000_000:
            return {"status":"backend_unavailable","controls":[],"backend":"winapp_cli"}
        return project(json.loads(result.stdout.decode("utf-8-sig")),req)
    except subprocess.TimeoutExpired:return {"status":"provider_timeout","controls":[],"backend":"winapp_cli"}
    except (OSError,ValueError,TypeError,UnicodeError):return {"status":"backend_unavailable","controls":[],"backend":"winapp_cli"}

def preferred_reader(req):
    from .desktop_controls import _read
    first=read(req)
    if first.get("controls"):return first
    second=_read(req)
    return {**second,"backend":"managed_uia","alternative_backend_status":first["status"]}
