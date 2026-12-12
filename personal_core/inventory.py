"""Local read-only Windows inventory. No program launch, network scan or cloud export."""
import argparse
import json
import platform
import sys
from .diagnostics import snapshot

def normalize_apps(rows):
    apps={}
    for row in rows:
        name=row.get("name")
        if not isinstance(name,str) or not name.strip(): continue
        name=name.strip()[:250]
        version=row.get("version")
        version=version.strip()[:100] if isinstance(version,str) else ""
        key=(name.casefold(),version.casefold())
        apps.setdefault(key,{"name":name,"version":version})
    return sorted(apps.values(),key=lambda x:(x["name"].casefold(),x["version"]))[:3000]

def installed_apps():
    if sys.platform!="win32":
        return {"status":"unsupported","apps":[],"coverage":"Windows uninstall registry only"}
    import winreg
    rows=[]; unavailable=0; sources=0
    base=r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive in (winreg.HKEY_LOCAL_MACHINE,winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_64KEY,winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive,base,0,winreg.KEY_READ|view) as root:
                    sources+=1
                    count=min(winreg.QueryInfoKey(root)[0],10000)
                    for i in range(count):
                        try:
                            with winreg.OpenKey(root,winreg.EnumKey(root,i),0,winreg.KEY_READ|view) as item:
                                name=winreg.QueryValueEx(item,"DisplayName")[0]
                                try: version=winreg.QueryValueEx(item,"DisplayVersion")[0]
                                except OSError: version=""
                                rows.append({"name":name,"version":version})
                        except OSError: continue
            except FileNotFoundError: continue
            except OSError: unavailable+=1
    return {"status":"ok" if sources and not unavailable else ("partial" if sources else "unavailable"),"apps":normalize_apps(rows),"coverage":"Windows uninstall registry only; portable and Store apps may be missing","local_only":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("apps","system"))
    a=p.parse_args()
    print(json.dumps(installed_apps() if a.action=="apps" else snapshot(),ensure_ascii=False,indent=2))

if __name__=="__main__": main()
