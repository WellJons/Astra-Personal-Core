"""Check the staged runtime actually survived packing, independent of CLI integrity verification."""
import sys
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
        if m!=expected_manifest or set(m.get("permissions",{}))!={"fire_trigger"}:
            raise ValueError("Unexpected manifest or permissions")
        if "requirements.txt" not in names: raise ValueError("Dependencies missing")
        for name in names:
            low=name.lower()
            if any(part in low.split("/") for part in (".git",".venv","__pycache__")) or low.endswith((".sqlite",".sqlite3",".db",".env")):
                raise ValueError("Unexpected local data")
    print("Bundle runtime and manifest verified")

if __name__=="__main__": check(*sys.argv[1:])
