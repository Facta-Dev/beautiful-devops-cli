# Channels and updates (playbook §5–§6, Appendix C–G)

Digest of
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
§5 (distribution channels), §6 (update channels and rollout) and the
channel appendices. The recurring doctrine: one signed binary set feeds
every channel, the update system is a signed pointer, and every channel
can be pinned, mirrored or halted by an administrator.

## Distribution channels (§5)

- **GitHub Releases (canonical, §5.1)**: create the release **as a draft**
  from the tag, upload all artifacts plus signatures, SBOM and provenance,
  run verification, then publish; mark prereleases correctly; release notes
  generated from the changelog and reviewed; enable immutable releases if
  available (verify) so assets cannot be replaced after publication.
- **Homebrew (§5.2)**: tap with a formula (cask for GUI-like installers);
  the release workflow computes SHA-256 from the **signed** archives and
  opens a bump PR (`brew bump-formula-pr` or a bump action); bottles built
  by CI for macOS arm64/x64 and Linux; `livecheck` configured; the formula
  installs the **notarized** binary and completions; `brew test` runs
  `--version`; no network at install beyond the release URL.
- **WinGet, Scoop, Chocolatey (§5.3)**: WinGet manifests (`installer`,
  `locale`, `version`) generated per release by automation
  (`komac`/`wingetcreate`), installer type zip (portable) or msi, SHA-256
  from the signed artifact, silent-install switches; track moderation
  status; fall back to update-manifest pinning if a bad version is live.
  Scoop: a bucket repository with `checkver`/`autoupdate`. Chocolatey:
  optional, built from the signed MSI/zip, moderation delays planned.
- **Linux repositories (§5.4)**: build `.deb`/`.rpm` with **nfpm**; publish
  to apt/dnf repositories on object storage + CDN (aptly/reprepro/
  `createrepo_c`), metadata **GPG-signed**; channels as separate suites;
  previous versions retained for pinning; install docs pin the repo key
  fingerprint. Snap/Flatpak by ADR (sandbox constraints vs. terminal
  tooling).
- **Docker (§5.5)**: multi-arch image on a minimal base (distroless/static,
  or Alpine for musl), non-root, read-only-filesystem-friendly, signed,
  SBOM + provenance attached; tags `X.Y.Z`, `X.Y`, `latest` (stable only);
  digest-pinned examples in the docs.
- **Installer script (§5.6)**: hosted on the CDN at versioned URLs; the
  script detects OS/arch/libc, downloads the archive from GitHub Releases,
  **verifies the SHA-256 and the cosign/minisign signature** (embedding the
  public key), installs to a user-writable directory (`~/.local/bin`,
  `%LOCALAPPDATA%\Programs\hmd`), prints PATH instructions, **never uses
  sudo** and **never edits shell rc files silently**; publish the script's
  SHA-256 in release notes; support version, channel and install-dir
  overrides plus `--dry-run`; document the manual verify-then-install path.
- **Other ecosystems (§5.7)**: any registry (PyPI, crates.io, Go modules,
  NuGet) rides trusted publishing/OIDC and provenance, the same names
  policy, and the same signing/SBOM pipeline.
- **Names (D12, §10)**: reserve the `@<org>` scope on npm and matching names
  on other registries before first publish; document the **only** official
  install commands; monitor confusable new packages (typosquat defense).

## The update system (§6)

- **Channels**: `canary` (internal/dogfood), `beta` (opt-in), `stable`
  (default). Each has a signed manifest `manifest/<channel>.json` with
  version, per-platform URLs/hashes/sizes, `minSupportedVersion`, cohort
  percentage, notes, and an Ed25519 signature.
- **Staged rollout**: `rollout.percent` increases over time; clients hash
  `installId` into a cohort; health gates — crash/error rates, update
  success, command error rates by version — control the increases and
  auto-halt on regression.
- **Promotion** is a **manifest change plus tag moves**, not a rebuild.
- **Backend coordination**: backend `upgrade-required` plus
  `minSupportedVersion` forces migration off broken or insecure versions;
  deprecation windows documented per major.
- **Enterprise policy**: `updates.disabled`, `pinnedVersion`, `channel`,
  `mirrorUrl`; offline bundles (archives + manifests + signatures + keys)
  for air-gapped sites.
- **Windows replacement**: the updater stages the new binary and swaps on
  next launch — a running exe cannot be overwritten.

## Channel templates (Appendices C–E, G)

The playbook ships a Homebrew formula template (App. C, per-OS/arch URLs
with the signed archive SHA-256s, completions, `brew test`), an installer
skeleton (App. D: download, `sha256sum -c`, `cosign verify-blob`, extract
to the user dir, no sudo, no rc edits), an apt repository layout (App. E:
GPG-signed `Release`/`InRelease` metadata from a KMS-held key, the pinned
fingerprint in the install docs), and a support matrix template (App. G:
channel, OS/arch, install command, verification, update path, owner,
rollback).
