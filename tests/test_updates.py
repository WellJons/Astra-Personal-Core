import unittest
from unittest.mock import patch
from personal_core.updates import BASE,release_info,check_update,verify_bytes,UpdateError
import hashlib

def fixture(version="0.18.0"):
    tag="local-v"+version
    name="astra-personal-core-"+version+"-noarch.astraplugin"
    return {"draft":False,"prerelease":False,"tag_name":tag,"assets":[{"name":n,"size":3,"digest":"sha256:"+hashlib.sha256(b"abc").hexdigest(),"browser_download_url":BASE+"/download/"+tag+"/"+n} for n in (name,"SHA256SUMS.txt")]}

class UpdateTest(unittest.TestCase):
    def test_numeric_version(self):
        with patch("personal_core.updates.latest",return_value=release_info(fixture("0.20.0"))):
            self.assertEqual(check_update("0.9.0")["status"],"update_available")
            self.assertEqual(check_update("0.20.0")["status"],"up_to_date")
            self.assertEqual(check_update("1.0.0")["status"],"installed_newer")
    def test_bad_release(self):
        for change in ({"draft":True},{"prerelease":True},{"tag_name":"v0.18.0"},{"assets":[]}):
            with self.assertRaises(UpdateError): release_info(fixture()|change)
    def test_url_and_digest(self):
        m=fixture();m["assets"][0]["browser_download_url"]="https://example.com/a"
        with self.assertRaises(UpdateError):release_info(m)
        m=fixture();m["assets"][0]["digest"]=None
        with self.assertRaises(UpdateError):release_info(m)
    def test_size_and_hash(self):
        version,name,assets=release_info(fixture())
        verify_bytes(b"abc",assets[name])
        for data in (b"abd",b"abcd"):
            with self.assertRaises(UpdateError):verify_bytes(data,assets[name])
    def test_network_failure(self):
        with patch("personal_core.updates.latest",side_effect=OSError()):
            self.assertEqual(check_update()["status"],"unavailable")

    def test_stage_full_verified(self):
        import io,json,tempfile
        from pathlib import Path
        from zipfile import ZipFile
        from unittest.mock import Mock
        from personal_core.updates import stage_update
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            version="0.99.0"
            name="astra-personal-core-"+version+"-noarch.astraplugin"
            stream=io.BytesIO()
            with ZipFile(stream,"w") as z:
                z.writestr("plugin.toml",'[plugin]\nid="astra-personal-core"\nversion="0.99.0"\n[entry]\nargs=["-m","src.personal_core.astra_plugin"]\n')
            body=stream.getvalue()
            sums=(hashlib.sha256(body).hexdigest()+"  "+name+"\n").encode()
            meta=fixture(version)
            payloads={}
            for asset,data in zip(meta["assets"],(body,sums)):
                asset["size"]=len(data)
                asset["digest"]="sha256:"+hashlib.sha256(data).hexdigest()
                payloads[asset["browser_download_url"]]=data
            with patch("personal_core.updates.latest",return_value=release_info(meta)),patch("personal_core.updates.config_dir",return_value=root),patch("personal_core.updates.shutil.which",return_value="trusted-cli"),patch("personal_core.updates.fetch_bytes",side_effect=lambda url,limit:payloads[url]),patch("personal_core.updates.subprocess.run",return_value=Mock(returncode=0)) as run:
                result=stage_update("0.16.0")
                self.assertEqual(result["status"],"downloaded_verified")
                self.assertFalse(result["installed"])
                self.assertEqual(Path(result["bundle"]).read_bytes(),body)
                self.assertEqual(run.call_args.args[0][:2],["trusted-cli","verify"])
                with self.assertRaises(UpdateError): stage_update("0.16.0")
