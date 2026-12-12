# GitHub updates without SSH or public Astra store

Owner decision: keep the GitHub repository public for easier development and downloads; do not list Personal Core in the Astra catalogue. Public release assets can be downloaded by anyone. No local profile, database, client data or credentials belong in the repository or release.

The CI builds and tests the existing astra-personal-core ID, then publishes each new local-vX.Y.Z release once. Existing releases are not replaced. The official store publication pipeline is removed.

https://github.com/WellJons/Astra-Personal-Core/releases

Version 0.17.0 adds personal_check_update and a manual/native-editor check action. They check a fixed GitHub API endpoint without a token, compare numeric versions and return the exact download link and expected SHA-256 from the release metadata. They do not download or install; no arbitrary URLs or queries. Version 0.18.0 adds the optional update_notifications setting enables a six-hour background check only while a saved native command listens to on_update_available. Configure the command explicitly in Astra's editor; attach a native notification or speech action. It fires at most once per version in the current plugin process and does not retry failed delivery immediately. Restarts may notify again. Disable the setting or remove the listener to stop background requests. No new permission ID, no automatic install. The fire_trigger reason now covers both events; Astra may review the changed manifest. Live routing remains untested.

From a source checkout, a local operator can stage a verified package using the installed trusted official CLI:
```powershell
py -3.12 -m personal_core.updates --installed 0.16.0 --download
```
Use the actual installed version. The downloader validates release metadata, byte limits, GitHub asset digests, checksum, manifest ID/version and permission allowlist, then runs the trusted local astra-plugin verify. It does not execute bundle contents, install updates, alter installed files or write credentials. Import the verified bundle through Astra's UI. GitHub-hosted hashes are integrity checks, not independent code signing or an Astra registry attestation.

Official documentation: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/5-publish/local-install.md . A manually imported plugin is not eligible for native automatic store updates. No silent installation or trust changes. No registry identity migration. Actual live download and import require desktop testing.
