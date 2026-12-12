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
