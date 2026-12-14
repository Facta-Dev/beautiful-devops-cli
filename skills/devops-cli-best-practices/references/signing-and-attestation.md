# Signing and attestation (playbook §4)

Digest of
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
§4 (signing and attestations). The recurring doctrine: every artifact is
signed and attested, users can verify it with commands published in the
docs, and a signed artifact that has never been executed on a clean machine
is not shippable.

| Target | Mechanism |
|---|---|
| Windows (exe/msi) | Authenticode with timestamp; key in HSM/cloud signing (e.g. Azure Artifact Signing); signing runs in an isolated, approval-gated job; SmartScreen reputation tracked |
| macOS (binary/pkg/zip) | Developer ID Application/Installer, hardened runtime, notarization (`notarytool`), staple pkg/dmg (bare binaries ride in notarized zips); arm64 binaries must be signed (at least ad-hoc) to run (verify current Apple rules) |
| Linux packages/repos | GPG-signed `.deb`/`.rpm` and repository metadata; key custody in KMS/HSM; public key published and pinned in install docs |
| Archives/OCI | cosign keyless signatures (the OIDC identity of the release workflow); `checksums.sha256` signed |
| Provenance | GitHub artifact attestations / SLSA provenance for archives, packages and images |
| SBOM | CycloneDX per target including the bundled runtime and all dependencies |

Verification commands are published in the docs: `gh attestation verify`,
`cosign verify-blob`, `npm audit signatures`, `rpm --checksig`,
`gpg --verify`, Windows `Get-AuthenticodeSignature`, macOS
`spctl --assess` / `codesign --verify`.

Post-build **runtime-toolchain smoke tests** are mandatory: some toolchain
versions have produced binaries that fail after signing on specific OS/arch
combinations, so every signed artifact is executed on a clean machine
before publication (verify toolchain changelogs). Signing and publishing
never run in the same job that builds; the signing job is isolated and
approval-gated, and agents never hold signing credentials (§12).
