"""Stage only tracked runtime source for the official Astra packer (src/ layout)."""
import argparse
import shutil
import tomllib
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent

def stage(destination, *, registry=False):
    dest=Path(destination).resolve()
    if dest.exists(): raise FileExistsError("Use a new staging directory")
    manifest=(ROOT/"plugin.toml").read_text(encoding="utf-8")
    parsed=tomllib.loads(manifest)
    if parsed["entry"]["args"]!=["-m","personal_core.astra_plugin"]:
        raise ValueError("Unexpected entry")
    manifest=manifest.replace('"personal_core.astra_plugin"','"src.personal_core.astra_plugin"',1)
    if registry:
        manifest=manifest.replace('id = "astra-personal-core"','id = "welljons-personal-core"',1)
    target=dest/"src"/"personal_core"
    target.mkdir(parents=True)
    (dest/"src"/"__init__.py").write_text("",encoding="utf-8")
    for p in sorted((ROOT/"personal_core").glob("*.py")):
        if p.is_symlink() or not p.is_file(): raise ValueError("Unexpected runtime source")
        shutil.copyfile(p,target/p.name)
    (dest/"plugin.toml").write_text(manifest,encoding="utf-8")
    shutil.copyfile(ROOT/"requirements.txt",dest/"requirements.txt")
    shutil.copyfile(ROOT/"README.md",dest/"README.md")
    shutil.copytree(ROOT/"locales",dest/"locales")
    return parsed["plugin"]["version"]

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("destination")
    p.add_argument("--registry",action="store_true",help="Stage under the proposed third-party registry ID")
    a=p.parse_args()
    print(stage(a.destination,registry=a.registry))
