# Installation readiness (development)

The dashboard is a standalone local UI. The native tools use the official Astra SDK and do not require a separate model. This project is not yet a published or verified Astra plugin. Do not disable Astra safeguards or alter its daemon settings to install it.

From a reviewed checkout in Windows PowerShell, with Python 3.12:

```powershell
py -3.12 -m personal_core.preflight
py -3.12 -m unittest discover -s tests -v
py -3.12 -m personal_core.dashboard
```

For native plugin development use an isolated virtual environment; the SDK is pinned. These commands do not register with Astra:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests_sdk -v
```

Official CLI: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/install-cli.md

After obtaining and verifying the official CLI, perform its manifest check and inspect its build output:

```powershell
astra-plugin check --strict .
astra-plugin build .
```

Verify the actual resulting bundle using astra-plugin verify with its actual path. Local import depends on the installed Astra version and its policy. Use Astra's supported import UI and review consent if it accepts the file; do not lower safeguards if refused. Official documentation: https://github.com/mihailinl/AstraPlugins/blob/HEAD/docs/en/5-publish/local-install.md .

Our manifest currently requests tools and command-editor actions, with no extra host RPC permissions. A locally imported bundle lacks registry attestation and automatic updates; the native plugin runs with user privileges. Do not import code you have not audited. The preflight is only a local readiness check, not proof of registration, compatibility or security. Packaging, installation and live tool calls still require Windows testing. No automatic download, installation or update is enabled.
