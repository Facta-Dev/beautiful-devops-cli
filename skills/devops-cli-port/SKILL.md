---
name: devops-cli-port
description: >-
  Port an existing CLI release pipeline onto the facta CLI release contract:
  laptop or console publishing into CI-only trusted publishing with OIDC and
  no stored tokens, install-script downloaders into an allowlisted npm meta
  package plus per-platform packages, unverified `curl | sh` installers into
  checksum- and signature-verifying user-space installs, per-channel rebuilds
  into one signed binary set feeding every channel, ad-hoc updates into
  signed channel manifests with staged rollouts and a min-supported gate —
  porting the rollback story with it, then writing a PORTING.md. Use whenever
  the user asks to adopt trusted publishing, move releases off laptops or
  stored tokens, package a binary for npm without install scripts, add
  channels, or install an updater, even if they don't say "port". Pairs
  with the devops-cli-best-practices skill.
---

# CLI release port

The goal is the release pipeline the playbook would have produced for the
same CLI: one signed build per target feeding every channel, npm trusted
publishing with provenance, verified installers, signed update manifests
with staged rollouts and a rollback story that works by pointer — with the
same published behavior during the migration, and the rollback and
containment path ported first. The deliverable is a working pipeline plus a
`PORTING.md`, not a half-migrated release.

> Playbook set: start with
> [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> then
> [`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md).
> `§N` cites that playbook's sections. Porting discipline (port behavior
> before convenience, tests first, record what changed) follows the same
> practice the other Beautiful port skills use.

## 1. Before the port

- **Inventory what exists.** How is the CLI published today: a laptop with
  `npm publish` and a stored token, a console-generated Homebrew bottle per
  channel, a rebuild-per-channel script, a bare `curl | sh` installer, an
  updater that checks a plain-text feed, or nothing at all? The inventory
  decides the port order.
- **Order by risk.** Stored publish credentials come first (§3.2, §13);
  then unverified installers (§5.6); then the update system (§6); then
  convenience channels. Never change binary behavior in the same step as
  changing how binaries are published.
- **Snap a baseline.** Before touching anything: current published versions
  per channel, download counts, the exact bytes each channel serves today
  (hashes), how users update and roll back today. The rollback story ports
  before the new pipeline goes live — a migration that loses the undo
  fails the port.

## 2. Port to trusted publishing (§3)

- **Tokens out first.** Enable trusted publishing on npm for each package,
  bound to the repo + workflow + `npm-publish` environment with required
  reviewers; remove every stored `NODE_AUTH_TOKEN`/`NPM_TOKEN` (§3.2). A
  token configured after OIDC is enabled silently bypasses the stronger
  path (§13).
- **Exercise before you depend on it.** Publish a prerelease through the
  OIDC path immediately after configuration (verify expiry rules) so the
  binding is proven, not assumed.
- **Split the giant multi-platform package** into the meta package and
  per-platform packages with `os`/`cpu`/`libc` constraints and versions
  locked to the meta package (§3.1). Delete every install script; the shim
  resolves the platform binary and prints guidance when nothing matches.
- **Add the files allowlist** and the publish-time contents audit
  (`npm pack --dry-run --json` diffed against the allowlist), then publish
  platform packages before the meta package (§3.3).
- **Pin the publishing toolchain** and record provenance in the release
  evidence.

## 3. One build, then every channel (§2, §5)

- **Stop rebuilding per channel.** One build per target on the §2.1 matrix
  (Linux x64/arm64 × glibc/musl, macOS x64/arm64, Windows x64/arm64),
  signed once, checksummed once, then published everywhere: GitHub
  Releases (draft → verify → publish), Homebrew bump PR from the signed
  archives, WinGet manifests, Scoop bucket, nfpm-built deb/rpm into a
  GPG-signed apt/dnf repo, the multi-arch non-root image, and the CDN
  installer (§2, §5).
- **Port the existing channels as consumers of one artifact set.** Any
  channel that serves different bytes per channel today is a rebuild
  anti-pattern (§13) — migrate it onto the canonical archive and record the
  bytes it used to serve in PORTING.md.
- **Sign everything** (§4): Authenticode, notarized macOS, GPG package
  metadata, cosign keyless for archives and images, SBOM and provenance per
  target, and the clean-machine smoke run before anything publishes.

## 4. Port the installer and the updater (§5.6, §6)

- **Rewrite `curl | sh` into verify-then-install**: compute the download
  URL, fetch the archive, verify SHA-256 and the embeddable signature,
  extract to a user-writable dir, print PATH instructions — never sudo,
  never editing rc files (§5.6, §13).
- **Replace plain-text update feeds with the signed channel manifest**
  (version, per-platform URLs/hashes, `minSupportedVersion`, rollout
  percentage, signature). Adopt the channels (§6) before wiring clients:
  `canary` internal, `beta` opt-in, `stable` default; the update client
  verifies the manifest signature and honors the min-supported gate.
- **Port the enterprise posture**: mirror/pin/disable policy, offline
  bundles for air-gapped sites, and the Windows stage-and-swap
  replacement step.

## 5. Port the safety nets (§7, §9)

- **Verification before promotion**: a post-publish job that installs from
  each channel on clean runners and runs the smoke suite; wire it before
  the first promotion, not after (§7, §13).
- **Port the rollback story with the pipeline**: dist-tag moves, manifest
  reversion, `npm deprecate`, the Homebrew/Scoop revert path, manifest
  pinning — rehearsed once in staging channels during the port with the
  time-to-contain measured (§9).
- **Reserve the names** (§10, D12): if the pack was published under names
  that were never reserved across registries, reserve them during the port
  and document the only official install commands.
- **Freeze the credential surface**: agents author workflows and templates
  via PRs; they never hold npm or signing credentials; signing runs in the
  protected, approval-gated job (§12).

## 6. Tests port first, then behavior

- Port the contents audit, the clean-machine smoke suite, and the
  update-tamper tests before cutting over publishing. Each is the test that
  proves the port works.
- The parity gate compares the ported pipeline against the **real old
  bytes**: the hash of each artifact the old pipeline served, the old
  install command output, the old update check payload — never against a
  hand-written simulation of it.
- A drill that cannot run is **not evidence**: if the clean-machine smoke or
  the containment rehearsal cannot run yet, the checklist stays unmarked in
  PORTING.md with the reason, the owner and a date, instead of a claim that
  will not survive a review.

## 7. PORTING.md

Every port ships one:

```markdown
# Porting <cli release pipeline> to the contract

## Source state
- inventory of publishing paths (laptop, CI, console) and stored credentials
- baseline captured: versions per channel, download counts, served artifact hashes
- how users install, update and roll back today

## What changed
- trusted publishing bindings, token removals (and rotations)
- package split: meta + per-platform; files allowlists; install scripts deleted
- build matrix consolidation; artifact set, signatures, SBOM, provenance
- installer rewrite; update manifest adoption; channel policy

## What did not change
- published CLI behavior, commands, exit codes (verified how)

## Verification
- engine run: N rules fired on the old pipeline, 0 on the ported one
- clean-machine smoke per channel, and the containment rehearsal, measured
- parity gate: compared against the real old bytes (captured, not simulated)

## Known gaps
- anything not yet under the contract, with an owner and a deadline
```

## 8. Rules of engagement

- Port behavior first, convenience never: the same install commands keep
  working through the migration (a deprecation window, not a hard break,
  documented per major).
- No parallel permanent pipelines: cutover is staged with abort criteria —
  the old path is removed in the same release the new one passes its
  verification.
- Agents may author workflows, scripts and release notes; they never run
  the publish, and they never hold the credentials of either path (§12).
- Pin provenance: record the registry source and resolution date for every
  pinned workflow action and toolchain version used in the port.
