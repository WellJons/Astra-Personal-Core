# Build and verify a local development bundle

The official Python packer collects src/, not arbitrary top-level packages. CI creates a clean staging directory, copies only runtime Python sources, requirements and README, and rewrites the staged entrypoint to src.personal_core.astra_plugin. The source checkout entrypoint remains unchanged.

The Windows workflow pins the official Astra CLI 0.5.2 release ZIP and checks its SHA-256 from the release API before running it. This digest check is not independent publisher attestation. It runs SDK tests, strict manifest validation, mock-daemon process conformance, reproducible noarch packaging, official verification and an independent runtime-content check. The artifact is uploaded only after these gates pass.

Workflow: https://github.com/WellJons/Astra-Personal-Core/actions/workflows/bundle.yml

The resulting ZIP artifact contains a .astraplugin, checksum and conformance report. It is not a registry-published or attested plugin. Installation remains subject to Astra's normal supported import policy; do not lower safeguards if refused. A mock daemon does not establish live cloud compatibility or actual installation. No local models or registry listing. The current manifest requests only fire_trigger.

Verified builds from main publish one GitHub Release per version only when the repository is private (local-vX.Y.Z), with the original plugin ID, direct bundle, checksum and conformance report. Build jobs have read-only repository access; the publishing job downloads and rehashes the artifact, never executes its code. Existing releases are never replaced. This is a private download channel, not an Astra native update channel. Packaging and publishing are disabled while the repository is public. See [updates](updates.md).
