# Installation and acceptance — local GitHub release

Personal Core uses Astra's native model and official SDK. The repository publishes CI-verified local-import bundles, not Astra store listings. Download the latest verified bundle from https://github.com/WellJons/Astra-Personal-Core/releases . Do not install an in-progress commit or disable host safeguards.

1. Before replacing an installed plugin, close Astra and other Personal Core writers. Use the current source checkout and the verified backup procedure in [maintenance](maintenance.md); keep the previous verified bundle too. Native host settings are separate.
2. Check the SHA256SUMS.txt published with the bundle, and use the trusted official astra-plugin CLI to verify the actual file. GitHub hashes provide integrity, not independent code signing.
3. Import through the supported Astra UI, retaining plugin ID astra-personal-core. Review the existing fire_trigger and speak permissions. No new permission ID is introduced in 0.56.0.
4. Enable only desired native profile, music fallback, library, voice, reminders or update settings. Diagnostics sharing is an independent local opt-in. Brave requires your own optional API credentials.
5. Confirm the installed version using personal_core_status and run [desktop acceptance](desktop-acceptance.md). Record actual outcomes rather than assuming CI proves host behavior.

If import is refused or a regression occurs, do not bypass the host. Keep the last working package and backup; consult maintenance for manual data recovery. Downgrade support and host preservation of config need live confirmation. The updater can optionally stage verified packages; it never installs them. See [updates](updates.md).

Developer setup: Python 3.12, pinned SDK in requirements.txt; run `py -3.12 -m unittest discover -s tests -v` and `py -3.12 -m unittest discover -s tests_sdk -v` in the configured environment. Official CLI: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/install-cli.md .
