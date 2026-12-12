# Updates without SSH

## Current install: GitHub Releases

https://github.com/WellJons/Astra-Personal-Core/releases

Each new version on main is built and tested, then released as local-vX.Y.Z once. Download the direct .astraplugin asset, not the source archive. The existing plugin ID remains astra-personal-core. Use the supported file import in Astra. No installed files are modified by this repository.

## Native automatic updates (requires initial registry onboarding)

Official documentation:
- https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/5-publish/local-install.md
- https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/5-publish/release-with-ci.md
- https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/5-publish/get-listed.md

Local imports never automatically become store installs. The official store can update installed plugins, with permission-change review, from GitHub release assets attested by Astra's pinned reusable workflow. This is the intended route. Do not edit the installed plugin directory, bypass consent, enable developer mode for production, or run a silent downloader.

The current ID begins with the reserved astra- prefix. A third-party registry build needs a different ID, provisionally welljons-personal-core. The old local installation is retained until migration is deliberately performed. Registering a public listing requires owner account consent and a repository binding from https://astra.minice.ai/plugins. The first listing may require moderator review. No binding has been minted, no listing submitted, no author identity invented. A binding is public metadata, not an API password; create it through the official panel and add it to the repository yourself. The actual store install must be done once, not assumed from the old import. Local databases live outside the plugin directory; back them up before migration; native settings and commands may need recreation. Avoid running two copies concurrently.

## Prepared opt-in automation

The candidate preparation and conformance check run on main as a dry run. The actual registry tag and release are disabled unless repository variable `ASTRA_REGISTRY_RELEASES` equals `true`. Before enabling it, mint your own binding in the official panel and commit the exact generated first line to `.well-known/astra-plugin-owner` on main. Do not copy somebody else's binding. Create the variable in GitHub Settings → Secrets and variables → Actions → Variables. Run the Astra bundle workflow manually on main once (or push the next version). The verified registry variant is staged separately with ID `welljons-personal-core`, then an immutable `registry-vX.Y.Z` tag is created from a snapshot commit; the original local ID and main source remain unchanged. The tag starts the pinned official reusable workflow through workflow_dispatch. The GitHub-generated tag does not rely on a recursive push event. On manual dispatch the official registry wake may be skipped; the registry can discover the release during polling. No existing tag or release is overwritten. For a failed official workflow use its retry or dispatch at the existing tag, rather than retagging. Review the first attested release and submit it in the official panel once. Public listing requires owner authorization and registry acceptance; automatic updates only after installing the catalog version. This opt-in path is prepared but not yet exercised with a real owner binding or registry acceptance.
