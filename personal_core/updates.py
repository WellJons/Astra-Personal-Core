"""Fixed-repository update discovery and explicit local staging, never installation."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import tomllib
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path
from zipfile import ZipFile, BadZipFile
from . import __version__
from .profile import config_dir

REPO="WellJons/Astra-Personal-Core"
API="https://api.github.com/repos/"+REPO+"/releases/latest"
BASE="https://github.com/"+REPO+"/releases"
MAX_BUNDLE=20*1024*1024
DIGEST=re.compile(r"sha256:[0-9a-f]{64}\Z")
VERSION=re.compile(r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\Z")
class UpdateError(ValueError): pass
def version_tuple(value):
    if not isinstance(value,str) or not VERSION.fullmatch(value): raise UpdateError("Invalid version")
    return tuple(map(int,value.split(".")))

class GitHubRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!="https" or u.hostname not in {"github.com","api.github.com","release-assets.githubusercontent.com","objects.githubusercontent.com"} or u.username or u.password or u.port not in (None,443):
            raise UpdateError("Unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch_bytes(url,limit):
    opener=urllib.request.build_opener(GitHubRedirect())
    req=urllib.request.Request(url,headers={"User-Agent":"Astra-Personal-Core-Updater","Accept":"application/vnd.github+json" if url==API else "application/octet-stream"})
    with opener.open(req,timeout=10) as response:
        data=response.read(limit+1)
        if len(data)>limit: raise UpdateError("Response exceeds size limit")
        return data

def release_info(meta):
    if not isinstance(meta,dict) or meta.get("draft") is not False or meta.get("prerelease") is not False: raise UpdateError("Not a stable release")
    tag=meta.get("tag_name")
    if not isinstance(tag,str) or not tag.startswith("local-v"): raise UpdateError("Unexpected tag")
    version=tag[7:]; version_tuple(version)
    name=f"astra-personal-core-{version}-noarch.astraplugin"
    assets=meta.get("assets")
    if not isinstance(assets,list): raise UpdateError("Invalid assets")
    selected={}
    for filename,limit in ((name,MAX_BUNDLE),("SHA256SUMS.txt",4096)):
        matches=[a for a in assets if isinstance(a,dict) and a.get("name")==filename]
        if len(matches)!=1: raise UpdateError("Missing or duplicate asset")
        a=matches[0]
        expected=BASE+"/download/"+tag+"/"+filename
        if a.get("browser_download_url")!=expected or type(a.get("size")) is not int or not 0<a["size"]<=limit or not isinstance(a.get("digest"),str) or not DIGEST.fullmatch(a["digest"]):
            raise UpdateError("Invalid release asset metadata")
        selected[filename]={"url":expected,"size":a["size"],"digest":a["digest"]}
    return version,name,selected

def latest():
    return release_info(json.loads(fetch_bytes(API,512*1024)))

def check_update(installed=__version__):
    try:
        version,name,assets=latest()
        current=version_tuple(installed); remote=version_tuple(version)
        return {"status":"update_available" if remote>current else "up_to_date" if remote==current else "installed_newer",
                "installed_version":installed,"latest_version":version,"release_url":BASE+"/tag/local-v"+version,
                "download_url":assets[name]["url"],"sha256":assets[name]["digest"][7:],"downloaded":False,"installed":False,
                "official_verifier_available":bool(shutil.which("astra-plugin")),"manual_import_required":True,
                "registry_listing":False,"note":"Metadata only. Install through Astra's supported file import; verify the package first."}
    except (OSError,ValueError,TypeError):
        return {"status":"unavailable","installed_version":installed,"installed":False,"downloaded":False}

def verify_bytes(data,asset):
    if len(data)!=asset["size"] or "sha256:"+hashlib.sha256(data).hexdigest()!=asset["digest"]:
        raise UpdateError("Asset digest or size mismatch")

def verify_manifest(bundle,version):
    with ZipFile(bundle) as z:
        if z.namelist().count("plugin.toml")!=1: raise UpdateError("Unexpected manifest count")
        entry=z.getinfo("plugin.toml")
        if entry.file_size>65536: raise UpdateError("Manifest too large")
        m=tomllib.loads(z.read(entry).decode("utf-8"))
    if m.get("plugin",{}).get("id")!="astra-personal-core" or m["plugin"].get("version")!=version:
        raise UpdateError("Unexpected identity or version")
    if set(m.get("permissions",{}))-{"fire_trigger","speak"} or m.get("entry",{}).get("args")!=["-m","src.personal_core.astra_plugin"] or m.get("entry",{}).get("command")!="python" or set(m.get("capabilities",{}))-{"tools","actions","triggers","web_search","music_provider"}:
        raise UpdateError("New permissions or unexpected entrypoint; manual review required")

def verify_folder(folder,version,name,assets,exe):
    for filename,asset in assets.items():
        path=folder/filename
        if not path.is_file() or path.is_symlink() or path.stat().st_size!=asset["size"]:
            raise UpdateError("Staged asset missing or changed")
        verify_bytes(path.read_bytes(),asset)
    bundle=folder/name
    records=(folder/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    expected=assets[name]["digest"][7:]
    if len(records)!=1 or not re.fullmatch(expected+r"\s+\*?"+re.escape(name),records[0],re.I):
        raise UpdateError("Checksum record mismatch")
    verify_manifest(bundle,version)
    try:
        result=subprocess.run([exe,"verify",str(bundle)],capture_output=True,stdin=subprocess.DEVNULL,timeout=60,shell=False)
    except (OSError,subprocess.TimeoutExpired) as exc:raise UpdateError("Official verifier unavailable") from exc
    if result.returncode:raise UpdateError("Official verification failed")

def stage_update(installed,verifier="astra-plugin",*,expected_version=None,reuse_existing=False):
    version,name,assets=latest()
    if expected_version is not None and version!=expected_version:
        return {"status":"release_changed","installed":False}
    if version_tuple(version)<=version_tuple(installed):return {"status":"no_newer_release","installed":False}
    exe=shutil.which(verifier)
    if not exe:raise UpdateError("Trusted official astra-plugin CLI is required")
    root=config_dir()/"updates"
    if root.is_symlink():raise UpdateError("Unexpected update directory")
    root.mkdir(parents=True,exist_ok=True)
    dest=root/version
    if dest.exists() or dest.is_symlink():
        if not reuse_existing or dest.is_symlink() or not dest.is_dir():
            raise UpdateError("Version already staged; review existing file")
        verify_folder(dest,version,name,assets,exe)
        return {"status":"already_staged","version":version,"bundle":str(dest/name),"installed":False}
    with tempfile.TemporaryDirectory(prefix="pending-",dir=root) as tmp:
        folder=Path(tmp)/"verified";folder.mkdir()
        for filename,asset in assets.items():
            data=fetch_bytes(asset["url"],asset["size"])
            verify_bytes(data,asset)
            (folder/filename).write_bytes(data)
        verify_folder(folder,version,name,assets,exe)
        if dest.exists() or dest.is_symlink():raise UpdateError("Concurrent staging")
        folder.rename(dest)
    return {"status":"downloaded_verified","version":version,"bundle":str(dest/name),"installed":False}

def prepare_update(installed,version):
    """Fixed repository and trusted local CLI only; never import or execute a bundle."""
    if not shutil.which("astra-plugin"):
        return {"status":"verifier_missing","installed":False}
    try:return stage_update(installed,expected_version=version,reuse_existing=True)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,BadZipFile):
        return {"status":"verification_or_download_failed","installed":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed",required=True)
    parser.add_argument("--download",action="store_true")
    parser.add_argument("--verifier",default="astra-plugin")
    args=parser.parse_args()
    try:
        result=stage_update(args.installed,args.verifier) if args.download else check_update(args.installed)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,BadZipFile) as exc:
        result={"status":"unavailable","message":str(exc) if isinstance(exc,UpdateError) else "Update failed","installed":False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
