# Release pipeline, observability and containment (playbook §7, §9, §11, Appendix F)

Digest of
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
§7 (the release pipeline graph), §11 (observability and adoption metrics)
and §9 (containment and rollback). The recurring doctrine: promotion is a
gate on evidence, every pointer move is reversible, and containment is a
rehearsed runbook rather than an improvisation.

## The release graph (§7)

```text
build → verify → sign → smoke_clean → approve → publish_npm →
publish_assets → verify_channels → promote → seal
```

- **build**: one deterministic build per target across the matrix (Linux
  x64/arm64 × glibc/musl, macOS x64/arm64, Windows x64/arm64).
- **verify**: unit, contract, golden, PTY e2e on three OSes, the security
  corpus, update tamper tests, performance budgets, docs build.
- **sign**: isolated signing runner; Authenticode, macOS sign + notarize,
  GPG package metadata, cosign keyless, attestations, SBOM.
- **smoke_clean**: install from the archive on clean VMs per OS, run
  `--version`, doctor, a PTY hello, uninstall.
- **approve**: a human release owner approves with the evidence bundle.
- **publish_npm**: trusted publishing (OIDC), platform packages then meta
  package, tag `next`.
- **publish_assets**: GitHub release draft→public, Homebrew PR, WinGet PR,
  Scoop bump, apt/rpm repos, Docker push, CDN upload.
- **verify_channels**: install from each channel on clean runners and run
  the smoke suite — all pass or the release stops.
- **promote**: staged rollout (`canary`, then 10 %, 10 %, 50 %, 100 %)
  gated on crash/error rates, update success and command error rates by
  version.
- **seal**: the evidence bundle (§10: artifact hashes, signatures,
  provenance, SBOM, test/PTY/security reports, package-content diff,
  channel verification results, approvals, rollout log).

`forbidden`: publishing without approval; publishing with a stored token;
promoting an unverified channel; bundling unexpected files.

**Post-publish verification** installs from each channel on clean runners,
checks signatures and provenance, runs the smoke suite and records
results; `latest`/`stable` do not move until it passes.

## Observability and adoption (§11)

- **Adoption**: downloads per channel/OS/arch (registry stats, release
  assets, package-manager stats), active versions (opt-in telemetry),
  update success and time-to-adopt, install failures by OS/libc.
- **Quality**: crash and error rates per version (opt-in), command error
  rates by exit code, startup time p50/p95, doctor failures.
- **Security**: provenance-verification adoption, unsigned-artifact
  reports, advisory response time.
- A **release health dashboard** with markers per channel/percentage
  alerts the CLI on-call with runbooks linked.

## Containment and rollback (§9)

| Situation | Action |
|---|---|
| Defective release (non-security) | halt rollout (manifest percent 0); move `latest`/`stable` to the last good version; `npm deprecate` the bad version; revert Homebrew/Scoop PRs; pin via manifest; patch release |
| Security issue / malware suspicion | kill switch (policy/remote config); manifest pin + `minSupportedVersion`; unpublish only if necessary; revoke/rotate credentials; publish an advisory (GitHub Security Advisory/CVE); notify users and package-manager maintainers; preserve evidence |
| Compromised npm/maintainer account or workflow | disable the trusted-publisher binding; rotate org owners/2FA; audit releases and provenance; re-publish clean versions; report to registry security; verify all channels |
| Signing key / identity compromise | revoke certificates and keys; rotate repo signing keys; publish new fingerprints; re-sign supported versions |
| WinGet/Chocolatey stuck on a bad version | update-manifest pin + `minSupportedVersion`; submit the corrected manifest or removal; communicate |
| Backend incompatibility | `upgrade-required` with guidance; compatibility shim or backend rollback; fast CLI patch |

Rehearse containment each release train in staging channels and measure
time to contain. The malicious/defective-version runbook (Appendix F) is
the drill script: declare the incident and freeze publishes; move
rollout to 0 % and pin; move npm `latest` back and deprecate; revert
package-manager PRs; rotate credentials and publish an advisory when
security-sensitive; verify a clean install from every channel; publish the
patched version; postmortem into gate improvements.
