# Release checklist (playbook §8, §12–§14)

Digest of
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
§8 (per-CLI quality gates), §12 (agents and automation), §13
(anti-patterns) and §14 (definition of done and checklists). The
[`devops-cli-review`](../../devops-cli-review/SKILL.md) skill runs against
this file.

## What agents do (§12)

Agents author workflows, nfpm/Homebrew/WinGet templates, install scripts
and release notes via PRs; **publishing and signing run only in protected,
human-approved jobs**; agents never hold npm or signing credentials.
Changes to signing, installers, the updater, manifests and workflows take
the feature-delivery graph with the security fan-out (`MASTER` §6.1–§6.2).
A release-evidence check (§12 skills) compiles the evidence bundle, checks
the package-content diff and verifies signatures before signing off.

## Quality gates specific to CLI delivery (§8)

| Gate | Source |
|---|---|
| Three-OS matrix incl. musl, terminal matrix subset, PTY e2e | `CLI` §14 |
| Escape-sequence injection corpus, path traversal, command injection, secrets-in-logs | `CLI` §10, §14 |
| Update tamper/downgrade tests; manifest signature verification | `CLI` §12.3 |
| Startup/render/memory budgets | `CLI` §11 |
| Package contents audit, size budgets, license report, SBOM completeness | this play §3.3, §4 |
| Install/upgrade/uninstall tests per channel; PATH behavior | this play §7 |
| Docs and command reference generated from the command registry; completions included | `CLI` §4.5 |
| Backend compatibility (min API version, `upgrade-required` flows) | `BACKEND` contract tests |

## Anti-patterns (§13)

| Anti-pattern | Why it fails |
|---|---|
| Long-lived npm tokens in CI (or tokens coexisting with OIDC) | credential theft; bypasses the stronger path |
| `postinstall` scripts or downloading binaries at install time | supply-chain risk; breaks `--ignore-scripts` |
| Publishing from laptops; publishing without approval | unreviewed, unauditable releases |
| Unsigned binaries or missing provenance/SBOM | no verification; policy engines reject |
| Moving `latest`/`stable` before post-publish verification | broken installs for everyone |
| Unpublishing as the normal rollback | breaks dependents; policy limits |
| `curl \| sh` installers without checksum/signature, with sudo, or editing rc files | trust and safety failure |
| Different binaries per channel (rebuilds) | unverified bytes |
| Bundling unexpected files in packages | secret/IP leakage |
| One package for all platforms with a giant payload | slow installs, no platform constraints |
| No reserved names across registries | typosquatting |
| No min-version gate / `upgrade-required` | old broken clients linger |

## New channel DoD (§14.1)

- Artifacts derive from the signed build matrix; checksums, signature,
  provenance and SBOM linked.
- Automation (PR/publish) with scoped credentials in protected
  environments; no long-lived tokens where federation exists.
- A post-publish verification job installs and smoke-tests from the channel
  on clean runners.
- The rollback procedure is documented and rehearsed; the kill switch and
  manifest pin work.
- Docs list the official install command, verification steps, and
  uninstall.

## Per-release checklist (§14.2)

- Version/tag consistent across binary, packages, manifests, docs.
- Three-OS (incl. musl) tests, PTY e2e, security corpus, update-tamper
  tests green; budgets met.
- Package contents audit clean; secrets scan clean; license report and SBOM
  complete.
- Signing/notarization verified on artifacts; signatures verified on clean
  machines.
- Approval recorded; the npm trusted-publishing job succeeded; all channels
  verified before promotion.
- Rollout percentages and health gates configured; evidence sealed.

## Quarterly checklist (§14.3)

- Rotate signing/repository keys per policy; review npm/GitHub org owners
  and 2FA; audit trusted-publisher bindings.
- Re-verify package-manager policies and moderation timelines; refresh the
  install docs.
- Rehearse the malicious-version containment and key-compromise runbooks.
- Review typosquat monitoring and reserved names.
