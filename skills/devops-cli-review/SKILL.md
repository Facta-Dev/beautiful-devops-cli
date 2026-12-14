---
name: devops-cli-review
description: >-
  Review a CLI release setup — npm publishing, the artifact set, signing and
  SBOM, the distribution channels, the installer script, the update system,
  the release workflows — against the facta CLI release playbook, and write
  a prioritized report where every finding cites the rule it breaks and
  shows the fix. Use whenever the user asks to review, audit, or check a
  release pipeline, an npm package layout, a Homebrew/WinGet/apt/Docker
  channel, an install script, or an update manifest, or asks whether their
  CLI is ready to ship publicly, even if they don't say "review". Pairs with
  the devops-cli-best-practices skill, which covers building new release
  setups.
---

# CLI release review

Review a CLI release setup against the same contract the
`devops-cli-best-practices` skill teaches, and report what to change. The
output is a review, not a rewrite: the reader decides what to fix. Only
rewrite workflows or package manifests when the user asks for that.

> Playbook set: start with
> [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> then
> [`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md).
> This skill restates that contract as a review checklist; `§N` cites its
> sections. Supply-chain findings also draw on
> [`PLAYBOOK_SECURITY.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_SECURITY.md)
> §11. When a Python toolchain is available, run
> `python3 lints/engine.py <files>` from the beautiful-devops-cli repo on
> the workflows and package manifests under review; the rules there are the
> machine-checkable subset of §2.2–§3, §4–§5.6, §6–§7, §10 and §13.

## Deterministic pre-pass (Open Code Review)

Before walking the checklist, let `ocr` decide *what* to review and seed the
rule set:

1. `ocr delegate preview --format json` lists the reviewable files, the
   excluded files and the reason; review every reviewable file.
2. `ocr delegate rule --format json <path...>` returns the base rule group per
   language; treat it as the minimum bar under this skill's categories.
3. For a deeper pass, `ocr review --audience agent --format json --model <tier>`
   runs OCR's native pipeline over the same diff; fold its critical/high
   findings into the verdict.

Delegation is LLM-free. Native review reuses the Claude Code endpoint when
`ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN` are set, and takes the model
from `--model`. If `ocr` is not on `PATH`, note it and continue with the
checklist. A critical/high finding from either mode is a BLOCK.

## 1. Decide the scope

- **What to read.** Review exactly what the user pointed at: a release
  workflow or workflow set, the npm package layout, a Homebrew formula or
  WinGet manifest, an apt/rpm repo recipe, a Dockerfile, an install script,
  an update manifest, a diff — or the whole release setup. For a diff,
  review the changed lines and anything they break.
- **Which layer.** npm packaging and publishing (§3), signing (§4), the
  channels (§5), the update system (§6), the pipeline (§7), account and
  workflow hardening (§10). The threats differ: a publishing review hunts
  credential paths; an installer review hunts verification and root; a
  channel review hunts unverified bytes and dead rollback.
- **Machine-checkable first.** Run the engine on the workflows and
  `package.json` files under review; every finding the engine reports is a
  finding in the report, but the engine does not see everything — the
  rollback story, the backend gate and the name reservations need reading.

## 2. Priority order — what fails first

Rank findings by what can be lost:

1. **Credential exposure** — long-lived npm tokens in CI (or coexisting
   with OIDC), publish credentials on laptops, signing keys reachable by
   build jobs (§3.2, §10, §13, SECURITY §11). This is the worst tier: it is
   a supply-chain breach.
2. **Unverified install path** — `curl | sh` without checksum/signature,
   with sudo, or editing rc files; packages downloading binaries at install
   time (§3.1, §5.6, §13).
3. **Unsigned or unattested artifacts** — no cosign/notarization/GPG, no
   SBOM, no provenance; users cannot verify what they installed (§4, §13).
4. **Promotion ahead of verification** — `latest`/`stable` moved without
   post-publish verification, or a channel with no verification job (§3.3,
   §7, §13).
5. **Package contents violations** — missing files allowlist, unexpected
   bundled files, contents audit skipped (§3.1, §3.3, §13).
6. **Update-system gaps** — unsigned manifests, no `minSupportedVersion`, no
   staged rollout, no pinned/mirrored enterprise policy (§6, §13).
7. **Rebuild-per-channel** — different binaries per channel; unverified
   bytes (§1, §13).
8. **Workflow hardening** — unpinned actions, missing default-deny
   permissions, `pull_request_target` in release workflows (§10).
9. **Names and docs** — names not reserved across registries, no documented
   official install commands or verification steps (§4, §10).

Findings in tiers 1–2 are **must fix**: the release setup is not shippable
with them. A diff that breaks a rule the engine enforces is must-fix too.

## 3. What to check in npm publishing

- Trusted publishing enabled per package and bound to repo + workflow +
  environment; `id-token: write`, no tokens anywhere; 2FA with hardware
  keys; minimal owners (§3.2, §10).
- Platform packages published before the meta package; a failed publish
  fails the release (§3.2).
- Meta package + per-platform packages with `os`/`cpu`/`libc`, versions
  locked, shim without install scripts, fallback guidance (§3.1).
- `files` allowlist in every package; contents audit diffs the tarball;
  secrets and size budgets checked (§3.1, §3.3).
- dist-tag discipline: `latest` moves only after post-publish verification;
  deprecations move `latest` back; no unpublishing as rollback (§3.3, §13).

## 4. What to check in artifacts and channels

- One build per target across the §2.1 matrix (glibc and musl); one
  artifact set feeding every channel; version/tag consistency (§2, §14.2).
- Signing per target: Authenticode, notarized macOS, GPG package metadata,
  cosign for archives/images; checksums and SBOM ship with every set;
  verification commands published in the docs (§4).
- Clean-machine smoke across all three OSes before anything is promoted;
  the §8 gates green (§4, §8).
- Channels: the release is draft-then-verified; Homebrew's SHA-256s come
  from the signed archives; WinGet manifests carry the signed artifact's
  hash; apt/dnf metadata GPG-signed with the fingerprint pinned in docs;
  the image is non-root and digest-pinned in examples; the installer
  verifies then installs without sudo (§5).
- Update manifests are signed and gated: `minSupportedVersion`, cohort
  percentage, health gates, enterprise policy, offline bundles (§6).

## 5. What to check in workflows and accounts

- Publish and sign run only in protected, human-approved jobs; agents hold
  no publish or signing credentials (§1, §12).
- Workflows: `permissions` default-deny with per-job grants, actions pinned
  by SHA, no `pull_request_target`, isolated signing runners, cache
  isolation, artifact secret scanning (§10).
- Account posture: hardware-key 2FA on npm and GitHub, minimal owners,
  trusted-publisher bindings audited, registrar lock on the CDN domain
  (§10).
- Containment rehearsed each release train; time to contain measured; the
  malicious-version and key-compromise runbooks exist (§9).

## 6. Procedure

1. **Scan, then read.** Run `python3 lints/engine.py <files>` on the
   workflows and package manifests; note every report as a finding. Then
   read the rest of the setup fully — the rollback story, the update
   policy, the account posture — the engine only sees the file surface.
2. **Trace one credential.** Pick the publish path and follow it: who (or
   what) authenticates to the registry, from where, with what, and what
   happens when it leaks (§3.2, §10).
3. **Trace one install.** Pick the weakest channel and follow a user
   through it: download, verification, install location, PATH, update
   path, and how they would undo it (§5, §6, §9).
4. **Trace one artifact byte.** Follow one binary from build to install:
   the build job, the signing job, the checksum, the update-manifest
   entry — same hash everywhere, or a rebuild-per-channel finding (§1, §2).
5. **Write the report** (section 7). Cite `file:line`, the rule it breaks
   with the playbook section, and the smallest fix. Do not rewrite the
   files.
6. **End with what is already right.** Name the contract rules the setup
   already meets, so the reader calibrates the findings.

## 7. Report format

```markdown
# Review: <release setup, workflow set, or channel row>

Must fix
1. <finding> — <file:line> breaks <rule (playbook §N)>:
   <the smallest fix>

Should fix
2. ...

Consider
3. ...

What the release setup already does well
- <contract rules it meets>
```

Every finding gets a location, a rule citation with the playbook section,
and a fix. Group repeated issues (five channels without verification are
one finding with a list). Mark dated claims — npm token lifetimes, Apple
rules, package-manager moderation policies — with `(verify)` where the
playbook does.

[`examples/review-cli.md`](../../examples/review-cli.md) is the
**canonical report shape**: mirror its section order (Verdict, Must fix,
Should fix, Consider, What the release setup already does well) and its
finding anatomy (heading with `file:line` and the playbook sections,
quoted snippet, consequence, smallest fix).

Engine line numbers are **element-anchored**: the engine reports the line
of the offending element (the `NODE_AUTH_TOKEN:` key, the unpinned
`uses:`, the `postinstall:` script, or the release-upload step), not just
the file start. Remaining limitation: line numbers inside single-line flow
mappings (a `{ }` map written on one line) fall back to the document
start, and the shell/JSON rules anchor at regex line granularity.

## 8. Anti-pattern cheat sheet (§13)

Reject in review: long-lived npm tokens in CI or beside OIDC;
`postinstall` downloaders; laptop or unapproved publishing; unsigned
artifacts without provenance or SBOM; promotion before post-publish
verification; unpublishing as rollback; `curl | sh` without verification,
with sudo, or with rc edits; per-channel rebuilds; unexpected files in
packages; one giant multi-platform package; unreserved names; no
min-version gate.

See [`examples/review-cli.md`](../../examples/review-cli.md) for a full
worked report on a plausible flawed release setup.
