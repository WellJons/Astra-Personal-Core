"""Check the staged runtime actually survived packing, independent of CLI integrity verification."""
import sys
import json
import re
import tomllib
from pathlib import Path
from zipfile import ZipFile

def check(bundle,stage):
    stage=Path(stage)
    with ZipFile(bundle) as z:
        names=z.namelist()
        if len(set(names))!=len(names): raise ValueError("Duplicate entries")
        expected={p.relative_to(stage).as_posix() for p in (stage/"src").rglob("*.py")}
        if not expected or not expected.issubset(names): raise ValueError("Runtime source missing")
        for path in expected:
            if z.read(path)!=(stage/path).read_bytes(): raise ValueError("Runtime source differs")
        m=tomllib.loads(z.read("plugin.toml").decode("utf-8"))
        if m["entry"]["args"]!=["-m","src.personal_core.astra_plugin"]:
            raise ValueError("Unexpected entry")
        expected_manifest=tomllib.loads((stage/"plugin.toml").read_text(encoding="utf-8"))
        module_source=z.read("src/personal_core/__init__.py").decode("utf-8")
        version_match=re.search(r'^__version__\s*=\s*"([^"]+)"',module_source,re.M)
        if not version_match or m["plugin"]["version"]!=version_match.group(1):
            raise ValueError("Bundle manifest version differs from personal_core.__version__")
        # Compare semantic fields, not generated metadata or JSON formatting.
        for key in ("id","version","name","author"):
            if m["plugin"].get(key)!=expected_manifest["plugin"].get(key):
                raise ValueError("Unexpected plugin identity")
        if m.get("capabilities")!=expected_manifest.get("capabilities"):
            raise ValueError("Unexpected capabilities")
        if m.get("permissions")!=expected_manifest.get("permissions") or set(m.get("permissions",{}))!={"fire_trigger","speak"}:
            raise ValueError("Unexpected permissions")
        if json.loads(m["config"]["schema"])!=json.loads(expected_manifest["config"]["schema"]):
            raise ValueError("Unexpected config schema")
        if "requirements.txt" not in names: raise ValueError("Dependencies missing")
        for name in names:
            low=name.lower()
            if any(part in low.split("/") for part in (".git",".venv","__pycache__")) or low.endswith((".sqlite",".sqlite3",".db",".env")):
                raise ValueError("Unexpected local data")
    print("Bundle runtime and manifest verified")

if __name__=="__main__": check(*sys.argv[1:])
