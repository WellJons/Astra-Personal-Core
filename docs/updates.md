# Private updates without SSH

Owner decision: Personal Core is for private use only. No official registry submission or publishing workflow. Build and release jobs are gated on repository visibility being private. Repository visibility itself must be changed in GitHub Settings by the owner; a workflow guard cannot make the repository private. Previously public source, releases and workflow artifacts may remain accessible until visibility changes, and earlier third-party copies cannot be recalled.

Once private, each new version on main is tested and published as local-vX.Y.Z in the private repository. Download the bundle via your authenticated GitHub session; verify SHA256SUMS.txt and the official astra-plugin verify command, then import using the normal Astra UI. Use the same ID astra-personal-core. Do not copy tokens into Astra or the repository.

Official documentation: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/5-publish/local-install.md . A manually imported plugin is not eligible for native automatic store updates. A private download channel is not a silent installer. Never modify Astra plugin directories, trust metadata, or grant settings to simulate a store installation. An authenticated local downloader may stage a verified package; installation remains a separate supported action.

No public listing was submitted. No registry identity migration is needed. The GitHub account or its local credential helper must already be authorized to access this repository.
