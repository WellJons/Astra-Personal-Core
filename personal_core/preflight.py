"""Report installation readiness without changing any Astra settings."""
import importlib.metadata
import importlib.util
import json
import shutil
import sys
import tomllib
from pathlib import Path
from . import __version__

def manifest_check(path):
    try:
        m=tomllib.loads(Path(path).read_text(encoding="utf-8"))
        return (m.get("plugin",{}).get("id")=="astra-personal-core"
                and m.get("entry",{}).get("command")=="python"
                and m.get("entry",{}).get("args") in (["-m","personal_core.astra_plugin"],["-m","src.personal_core.astra_plugin"])
                and m.get("plugin",{}).get("version")==__version__
                and m.get("capabilities")=={"tools":True,"actions":True,"triggers":True,"web_search":True,"music_provider":True}
                and set(m.get("permissions",{}))=={"fire_trigger","speak"})
    except (OSError,ValueError,TypeError):
        return False

def report(root):
    try: sdk=importlib.metadata.version("astra-plugin-sdk")
    except importlib.metadata.PackageNotFoundError: sdk=None
    return {"python_3_12":sys.version_info[:2]==(3,12),
            "sdk_version":sdk,"sdk_matches":sdk=="0.6.5",
            "tkinter_present":importlib.util.find_spec("tkinter") is not None,
            "astra_plugin_cli_present":shutil.which("astra-plugin") is not None,
            "manifest_expected":manifest_check(Path(root)/"plugin.toml"),
            "host_registration_verified":False,
            "settings_modified":False}

def manifest_root():
    root=Path(__file__).resolve().parent.parent
    if root.name=="src" and (root.parent/"plugin.toml").is_file():return root.parent
    return root

if __name__=="__main__":
    print(json.dumps(report(manifest_root()),indent=2))
