---
name: devops-cli-best-practices
description: >-
  Ship a command-line product: npm first (trusted publishing with OIDC and
  provenance, a meta package plus per-platform packages, no install scripts
  and no binary downloads at install time), one signed build per target that
  feeds every channel (GitHub Releases, Homebrew, WinGet, Scoop, apt/dnf
  repos, Docker, an installer script), signed update manifests with canary/
  beta/stable channels and staged rollouts, min-supported-version gates, and
  rollback by pointer instead of deletion. Use this skill whenever you add or
  change a release pipeline, an npm package layout, a Homebrew formula, a
  WinGet manifest, an apt/rpm repo, a Docker image, an install script, or an
  update manifest for a CLI — or when someone asks whether the CLI release
  setup is production-ready. Synthesized from the facta CLI release
  playbook.
---

# CLI release best practices

> Playbook set: start with
> [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> the catalog, precedence and cross-playbook invariants — then
> [`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md),
> which this skill restates. The CLI product itself — command design, config,
> exit codes, terminal I/O — lives in
> [`PLAYBOOK_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_CLI.md);
> the security and testing contracts are
> [`PLAYBOOK_SECURITY.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_SECURITY.md)
> and [`PLAYBOOK_TESTS.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_TESTS.md).
> `§N` cites a playbook section of `PLAYBOOK_DEVOPS_CLI.md`. Dated claims the
> playbook marks carry that mark: npm token lifetime rules, Apple notarization
> rules, package-manager moderation policies, and trusted-publisher expiry
> behavior are pinned and verified at adoption, not memorized.

This skill teaches the contract a CLI release must satisfy before any user
installs from it. Deeper digests live in `references/`:

- [`npm-packages-and-publishing.md`](references/npm-packages-and-publishing.md) —
  the package layout and trusted publishing (§3, Appendices A–B).
- [`signing-and-attestation.md`](references/signing-and-attestation.md) —
  per-target signing, attestation, SBOM and the clean-machine smoke rule (§4).
- [`channels-and-updates.md`](references/channels-and-updates.md) — every
  distribution channel and the update system (§5, §6, Appendices C–G).
- [`release-pipeline-and-containment.md`](references/release-pipeline-and-containment.md) —
  the release graph, observability, containment and rollback (§7, §9, §11,
  Appendix F).
- [`review-checklist.md`](references/review-checklist.md) — the quality
  gates, anti-patterns, and the DoD and quarterly checklists (§8, §13, §14).

## 1. The ten rules that carry the contract (preamble)

1. **Publish from CI only, with workload identity** (§1, §3.2): npm trusted
   publishing (OIDC) with provenance; no long-lived publish tokens; humans
   approve the release environment.
2. **One build per target, many channels** (§1, §2): the same signed binaries
   feed npm platform packages, GitHub Releases, Homebrew, WinGet, Scoop,
   apt/rpm and Docker; promotion is a pointer move, never a rebuild.
3. **Packages contain exactly what we ship** (§1, §3.1, §3.3): allowlisted
   files, no install scripts, no downloads at install time; contents diffed
   on every release.
4. **Every artifact is signed and attested, and users can verify it** (§1,
   §4): npm provenance, `gh attestation verify`, cosign, Authenticode,
   Apple notarization, GPG-signed repos.
5. **Channels, not big bangs** (§1, §6): `canary` → `latest` → `stable`,
   staged rollouts through a signed update manifest with a
   min-supported-version gate coordinated with the backend.
6. **Rollback is by pointer, not by deletion** (§1, §9): move dist-tags,
   revert manifests, deprecate versions, pin updates; unpublishing is a last
   resort.
7. **Installers never need root** and never edit shell startup files
   silently (§1, §5.6).
8. **Verify on clean machines** (§1, §7): all three OSes, glibc and musl,
   before anything is promoted.
9. **Names are assets** (§1, §10): reserve package names and scopes across
   registries to block typosquatting.
10. **`latest` and `stable` move only after post-publish verification** (§3.3,
    §7): a pointer that moves on an unverified build breaks installs for
    everyone (§13).

## 2. Build matrix and artifact set (§2)

- Build per OS and architecture: Linux x64/arm64 on **glibc and musl**
  (built on the oldest supported glibc baseline, musl tested in Alpine),
  macOS x64/arm64, Windows x64/arm64 (§2.1).
- One release = one artifact set (§2.2): signed binary archives
  (`hmd-<version>-<os>-<arch>[-musl].tar.gz|zip`), optional `.msi` for
  managed fleets, `.deb`/`.rpm` packages (nfpm), the npm meta package plus
  per-platform packages, a multi-arch signed image (`ghcr.io/.../cli`),
  `checksums.sha256` (+ cosign bundle), a CycloneDX SBOM, provenance
  attestations, reviewed release notes, and a signed update manifest per
  channel.
- Version consistency (§14.2): version = git tag = binary `--version` = npm
  versions = update-manifest version. A mismatch fails the release.

## 3. npm packages and trusted publishing (§3)

- **Meta package + per-platform packages** via `optionalDependencies` with
  `os`/`cpu`/`libc` fields and a ~50-line shim as the bin; no `postinstall`,
  no network at install (§3.1). The shim prints actionable guidance and
  exits non-zero when no platform package matches (§3.1).
- **Trusted publishing** (§3.2): enable it per package bound to repo +
  workflow + `npm-publish` environment with required reviewers; `id-token:
  write`, no npm tokens in the repo; publish platform packages first, then
  the meta package, and fail the release if any publish fails.
- **Contents audit** (§3.3): CI runs `npm pack --dry-run --json` and diffs
  the file list against the allowlist; secrets and size budgets checked.
- **dist-tags** (§3.3): `canary`, `next`, `latest`; `latest` moves only after
  post-publish verification. Deprecate bad versions and move `latest` back;
  avoid unpublishing.

## 4. Signing and attestations (§4)

- Sign per target (§4): Windows Authenticode with an HSM/cloud signing job,
  macOS Developer ID + hardened runtime + notarization, Linux GPG-signed
  packages and repo metadata, cosign keyless for archives and images.
- SBOM per target including the bundled runtime; provenance for archives,
  packages and images (§4).
- Verification commands are published in the docs (§4): `gh attestation
  verify`, `cosign verify-blob`, `npm audit signatures`, `rpm --checksig`,
  `gpg --verify`, `Get-AuthenticodeSignature`, `spctl --assess`.
- Post-build **runtime-toolchain smoke tests** are mandatory (§4): some
  toolchain versions have produced binaries that fail after signing on
  specific OS/arch combinations, so every signed artifact is executed on a
  clean machine before publication.

## 5. Distribution channels (§5)

- **GitHub Releases is canonical** (§5.1): draft → verify → publish;
  prereleases marked; immutable releases if available.
- **Homebrew** (§5.2): a tap with a formula (or cask), SHA-256 computed from
  the signed archives by a bump PR, completions, `brew test` running
  `--version`, livecheck configured.
- **WinGet/Scoop/Chocolatey** (§5.3): manifests generated per release by
  automation with SHA-256 from the signed artifact; Scoop bucket with
  `checkver`/`autoupdate`; Chocolatey optional with moderation delays
  planned.
- **apt/dnf repos** (§5.4): nfpm-built `.deb`/`.rpm`, object-storage-hosted
  metadata GPG-signed, channels as suites, previous versions retained for
  pinning, install docs pin the key fingerprint.
- **Docker** (§5.5): multi-arch, minimal base, non-root, signed, SBOM +
  provenance attached, digest-pinned examples in docs.
- **Installer script** (§5.6): on the CDN at versioned URLs; detects
  OS/arch/libc; verifies SHA-256 and the cosign/minisign signature; installs
  to a user-writable directory; never uses sudo; never edits rc files
  silently; supports version/channel/install-dir overrides and `--dry-run`.

## 6. Update channels and rollout (§6)

- Channels `canary` (dogfood), `beta` (opt-in), `stable` (default); each has
  a signed manifest with version, per-platform URLs/hashes/sizes,
  `minSupportedVersion`, cohort percentage, notes and signature (§6).
- Staged rollout: manifest `rollout.percent` increases as health gates
  (crash/error rates, update success, command error rates by version) hold;
  auto-halt on regression (§6).
- Promotion is a **manifest change plus tag moves**, not a rebuild (§6).
- Backend coordination: `upgrade-required` plus `minSupportedVersion` forces
  migration off broken or insecure versions (§6).
- Enterprise policy: `updates.disabled`, `pinnedVersion`, `channel`,
  `mirrorUrl`; offline bundles for air-gapped sites (§6). Windows updater
  stages the new binary and swaps on next launch (§6).

## 7. Quality gates for CLI delivery (§8)

- Three-OS matrix including musl, the terminal matrix subset, PTY e2e; the
  escape-sequence injection corpus, path traversal, command injection and
  secrets-in-logs tests; update tamper/downgrade tests with manifest
  signature verification (§8).
- Startup/render/memory budgets met; package contents audit, size budgets,
  license report and SBOM completeness clean; install/upgrade/uninstall
  tested per channel with PATH behavior (§8).
- Docs and command reference generated from the command registry, completions
  included; backend compatibility checked (§8).

## 8. Anti-patterns (§13)

Reject in review: long-lived npm tokens in CI (or tokens coexisting with
OIDC); `postinstall` scripts or binaries downloaded at install time;
publishing from laptops or without approval; unsigned artifacts or missing
provenance/SBOM; moving `latest`/`stable` before post-publish verification;
unpublishing as the normal rollback; `curl | sh` installers without
checksum/signature, with sudo, or editing rc files; different binaries per
channel (rebuilds); unexpected files bundled in packages; one giant
multi-platform payload; unreserved names across registries; no
min-version gate.

## 9. Definition of done (§14)

A new channel is done when (§14.1): artifacts derive from the signed build
matrix with checksums, signature, provenance and SBOM linked; automation
uses scoped credentials in protected environments with no long-lived tokens
where federation exists; a post-publish verification job installs and
smoke-tests from the channel on clean runners; the rollback procedure is
documented and rehearsed and the manifest pin works; the docs list the
official install command, verification steps and uninstall. A release is
done per the §14.2 checklist (version/tag consistency, the §8 gates, the
contents audit, signing verified on clean machines, approval recorded, all
channels verified before promotion, rollout percentages and health gates
configured, evidence sealed). The quarterly checklist (§14.3) and the
channel DoD live in
[`review-checklist.md`](references/review-checklist.md); run
[`devops-cli-review`](../devops-cli-review/SKILL.md) against them.

## 10. Worked example

[`examples/review-cli.md`](../../examples/review-cli.md) is a full worked
review of a plausible flawed CLI release setup, produced with the
[`devops-cli-review`](../devops-cli-review/SKILL.md) skill.

A compliant slice of that setup, validated by this repo's policy engine:

```yaml
name: publish-npm
on: { workflow_dispatch: { inputs: { version: { required: true } } } }
permissions: {}
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: npm-publish
    permissions: { contents: read, id-token: write }
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
      - uses: actions/download-artifact@cc203385981b70ca67e1cc392babf9cc229d5806
        with: { name: cli-platform-packages, path: packages }
      - run: ./scripts/audit-package-contents.sh
      - run: npm publish packages/platform/linux-x64-musl --provenance --access public --tag next
      - run: npm publish packages/meta --provenance --access public --tag next
```

The environment with required reviewers, the `id-token: write` grant, the
SHA-pinned action, the default-deny top permissions, and the audited
contents before publish are §3.2 and §10 requirements the engine enforces —
not style preferences. A token env var (`NODE_AUTH_TOKEN`) beside OIDC is an
anti-pattern (§13).

```json
{
  "name": "@heimdall/cli",
  "version": "1.9.0",
  "bin": { "hmd": "bin/hmd.js" },
  "files": ["bin/hmd.js", "LICENSE", "README.md"],
  "optionalDependencies": {
    "@heimdall/cli-linux-x64-musl": "1.9.0",
    "@heimdall/cli-darwin-arm64": "1.9.0"
  },
  "publishConfig": { "access": "public", "provenance": true }
}
```

The scoped `files` allowlist, the per-platform `optionalDependencies`, and
the provenance-enforcing `publishConfig` are the §3.1 package shape; the
platform packages carry only the signed binary plus license and declare
`os`, `cpu` and `libc` (Appendix B).
