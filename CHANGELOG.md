# Changelog

All notable changes to this project are listed here. Versions follow
[Semantic Versioning](https://semver.org/), and the version lives in
`.claude-plugin/plugin.json`.

## 2026-12-14

### Added

- **The `channel-listing-optimizer` agent.** A core agent whose methodology
  is Facta-Dev's adaptation of the ei2 GTM content-and-keyword archetypes
  (https://facta.dev/products/ei2, MIT; see `CREDITS.md`): it mines the
  search wording users actually use from in-repo evidence and audits the
  distribution-channel listings — npm metadata, release notes, Homebrew
  desc, WinGet locale manifests, Docker labels, installer docs — against
  `PLAYBOOK_DEVOPS_CLI.md` §3.1, §5–§6, §11, §13–§14, returning a
  [BLOCK]/[WARN]/[OK] findings list with artifact anchors and the smallest
  fix, carrying the same no-fabricated-metrics guardrail.

### Changed

- **The `container-image-reviewer` agent.** A core review agent authored
  from this repo's own `PLAYBOOK_DEVOPS_CLI.md` — the Docker contract §5.5,
  with §4 signing and attestations, §5.6 verify-then-install, §6 promotion,
  §7 pipeline gates, §10 hardening and §13 anti-patterns — judging the
  container image as a release artifact: pinned minimal base and digest,
  non-root and minimal surface, build determinism, SBOM/provenance
  attestation, signing, registry choice, and how tags and docs integrate the
  update-channel contract. Findings follow the pack's review shape
  ([BLOCK]/[WARN]/[PASS] one per line with file anchors and the smallest
  fix) with an APPROVE/BLOCK verdict and an explicit statement of what stays
  unjudged — registry truth, image execution and cluster admission policy
  remain with the pipeline's verification nodes and human approval.
- **Graders split into narrow single-assertion graders.** The compound
  eval graders across the three skills were rewritten as one observable
  check per grader — a single file check or one trace check — so a judge
  can read and score each criterion independently; children of former
  compound graders keep the numbering (12 graders for the port case, 11
  for the release-wiring case, 10 for the review case).
- **Grader front matter normalized.** Split graders carry only the
  fields the installed eval CLI accepts — `type: llm`, `focus: trace`,
  `weight: 1` — keeping the enum free of schema drift.
- **Local eval artifacts stay uncommitted.** The runner writes runs
  under `skills/<skill>/evals/results/`; `check-skill.py` skips a
  `results` directory there and `.gitignore` covers the output, so
  report pages and kept sandboxes remain local-only.
- Established the changelog convention: every change to this repository
  ships a dated entry here in the same change; README.md carries the
  synthesis and link.
- Evaluated 2026-12-14 with `claude plugin eval` on the Ollama workhorse
  (`--model sonnet`, staged workspaces, with/without ablation): all three cases
  improve with the skills over the no-plugin baseline — mean deltas +0.52 / +0.39 / +0.20
  (best-practices / port / review).

## [Unreleased]

## [0.1.1] - 2026-12-14

Released with this date's content: see the details below.


- Nothing yet: the pack was distilled from
  [`PLAYBOOK_DEVOPS_CLI.md`](playbooks/PLAYBOOK_DEVOPS_CLI.md) and released
  as 0.1.0; changes land here before the next release.

## [0.1.0] - 2026-12-13

### Added

- **Three skills for the CLI release contract.**
  `devops-cli-best-practices` teaches publish-from-CI-only with workload
  identity (npm trusted publishing, OIDC, provenance, no stored tokens),
  the meta-package-plus-per-platform-packages layout with no install
  scripts, one signed build per target feeding every channel (GitHub
  Releases, Homebrew, WinGet, Scoop, apt/rpm repos, Docker, the installer
  script), signed update manifests with staged rollouts and a
  min-supported gate, rollback by pointer, and the clean-machine
  verification rule. `devops-cli-review` reviews release workflows,
  package layouts, channel recipes, installers and update manifests in a
  prioritized report where credential exposure and the unverified install
  path rank above everything. `devops-cli-port` moves an existing
  pipeline onto the contract — trusted publishing, the package split,
  verify-then-install installers, one-build-many-channels, the signed
  manifest — porting the rollback story first with a PORTING.md.
- **Playbook digests.** Five reference digests under
  `skills/devops-cli-best-practices/references/` (npm packages and
  publishing, signing and attestation, channels and updates, the release
  pipeline and containment, the review checklist), each citing the
  playbook section it restates.
- **Playbook mirror.** [`playbooks/`](playbooks/PLAYBOOK_DEVOPS_CLI.md)
  carries verbatim copies of the plays this pack implements: the CLI
  release play with the shared contracts (SECURITY, TESTS, AUDIT, URLS,
  CLAUDE_CODE) and the CLI product play.
- **A policy pack with proven rules.** `lints/engine.py` — a stdlib Python
  engine with ten rules, each mapping 1:1 to a playbook section
  (`PLAYBOOK_DEVOPS_CLI.md` §2.2, §3, §4–§6, §7, §10, §13), each with a
  failing and a passing fixture under `lints/fixtures/`, and
  `scripts/check-lints.sh` proving every rule fires and stays silent where
  required. Every rule ports to a workflow-policy checker (actionlint
  rules, zizmor, Checkov/Trivy config).
- **The YAML example gate.** `scripts/check-examples.py` validates every
  YAML code block in the README, CONTRIBUTING, `examples/`, and the skills:
  each parses through the engine's YAML subset parser and stays silent
  under all policy rules, or carries a skip reason in
  `scripts/examples.json` (first_line pins block order).
- **Gates and tests.** `scripts/check-skill.py` (frontmatter, links, evals,
  manifests), `scripts/check-lints.sh`, `scripts/check-examples.py`, and a
  `tests/` suite covering the checker and packager, the example gate, and
  the policy engine (rules, fixtures, rule table, exit codes).
- **A worked review.** `examples/review-cli.md`, produced with
  `devops-cli-review` on a plausible flawed release setup, marked as an
  example.
- **Eval cases.** One per skill: `wire-npm-release`, `review-release-setup`,
  `port-legacy-release`.
- A plugin icon generated by `assets/icon.py`.

[Unreleased]: https://github.com/Facta-Dev/beautiful-devops-cli/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/Facta-Dev/beautiful-devops-cli/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Facta-Dev/beautiful-devops-cli/releases/tag/v0.1.0
