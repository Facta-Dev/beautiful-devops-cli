<p align="center">
  <img src="assets/icon.png" alt="Beautiful DevOps CLI: a hexagon-cluster glyph with three wired nodes" width="160">
</p>

# Beautiful DevOps CLI

Three standard [Agent Skills](https://agentskills.io) and a policy pack that
teach coding agents to ship, review, and port **CLI release pipelines** —
npm trusted publishing, per-platform packages, signed binaries and
attested archives, GitHub Releases, Homebrew, WinGet, Scoop, apt/dnf
repos, Docker, installer scripts, and signed update channels:

- **`devops-cli-best-practices`** loads whenever an agent builds or changes
  a release pipeline, an npm package layout, a Homebrew formula, a WinGet
  manifest, an apt/rpm repo, a Docker image, an install script, or an
  update manifest, and steers it toward publish-from-CI-only with workload
  identity, one signed build per target feeding every channel, packages
  that contain exactly what they ship, user-verifiable artifacts, staged
  rollouts through signed manifests, and rollback by pointer instead of
  deletion.
- **`devops-cli-review`** reviews a release workflow, a package layout, a
  channel recipe, an install script, or an update manifest — and writes a
  prioritized report where every finding cites the playbook rule it breaks
  and shows the fix. Credential exposure and the unverified install path
  rank above everything.
- **`devops-cli-port`** moves an existing release pipeline onto the
  contract — laptop publishing with stored tokens onto trusted publishing
  with OIDC, `curl | sh` installers onto verify-then-install user-space
  installs, per-channel rebuilds onto one signed binary set, ad-hoc update
  feeds onto signed manifests — porting the rollback story first and
  writing a `PORTING.md`.
- **`lints/`** is a policy pack: ten stdlib-Python rules with failing and
  passing fixtures, a harness that proves every rule fires, and a checker
  that gates the examples in this repo.

They work with Claude Code, OpenAI Codex, GitHub Copilot, Cursor, Gemini CLI,
and any other agent that reads the Agent Skills format. The three skills
teach and enforce the CLI release contract; they are not the product itself
— no CLI binary, no npm package, and no signing service ships in this
repository.

### Changelog

Every change to this repository is recorded in [CHANGELOG.md](CHANGELOG.md) — Keep a Changelog format, dated entries, newest first (see CLAUDE.md for the convention). Latest, in one line: **Graders split into single-assertion graders with normalized front matter, eval-run artifacts made local-only, the changelog convention established, a new `channel-listing-optimizer` core agent bringing ei2's SEO/GEO listing methodology to the pack's distribution channels, and a new `container-image-reviewer` core agent judging the container image as a release artifact (pinned base/digest, non-root surface, signing, SBOM/provenance, tag and channel integration) from the repo's own PLAYBOOK_DEVOPS_CLI.md contract.**. Evaluated 2026-12-14: all three eval cases score positive deltas (+0.52 / +0.39 / +0.20).

## The playbooks

These skills are the runnable, machine-checked enforcement of the
[facta playbooks](https://github.com/Facta-Dev/ai-coding-playbook). Start with
[`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
the catalog, precedence and cross-playbook invariants — then read
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
for this layer, and use this repository as the worked example. The CLI
product the pipeline ships lives in
[`PLAYBOOK_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_CLI.md);
the shared contracts (`PLAYBOOK_SECURITY.md`, `PLAYBOOK_TESTS.md`,
`PLAYBOOK_URLS.md`, `PLAYBOOK_AUDIT.md`, `PLAYBOOK_CLAUDE_CODE.md`) apply
across the series. Verbatim copies of the playbooks this pack implements
sit under [`playbooks/`](playbooks/PLAYBOOK_DEVOPS_CLI.md).

This repository is one of the **twenty-one** implementations of the single
playbook set (the **1:n** series: `ai-coding-playbook` is the 1, the
Beautiful repositories are the n). It implements
`PLAYBOOK_DEVOPS_CLI.md`; the playbook governs this repository, and
implementation gaps are reported upstream. The rule is in
[`PLAYBOOK_MASTER_PART3.md` §12](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER_PART3.md).

## What the skills cover

Every rule in the skills is distilled from the playbook, and each section
cites the playbook section it restates:

- **Publish from CI only, with workload identity.** npm trusted publishing
  (OIDC) with provenance; no long-lived publish tokens; humans approve the
  release environment (§1, §3.2).
- **One build per target, many channels.** Linux x64/arm64 on glibc and
  musl, macOS x64/arm64, Windows x64/arm64 — signed once, checksummed once,
  then fed to npm platform packages, GitHub Releases, Homebrew, WinGet,
  Scoop, apt/rpm and Docker (§1, §2).
- **Packages contain exactly what we ship.** A meta package plus
  per-platform packages over `optionalDependencies` with `os`/`cpu`/`libc`
  and a tiny shim; allowlisted files, no install scripts, no downloads at
  install time; contents diffed on every release (§1, §3.1, §3.3).
- **Every artifact is signed and attested, and users can verify it.** npm
  provenance, `gh attestation verify`, cosign, Authenticode, Apple
  notarization, GPG-signed repos, CycloneDX SBOMs — with the verification
  commands published in the docs (§1, §4).
- **Channels, not big bangs.** `canary` → `latest` → `stable`, staged
  rollouts through a signed update manifest with `minSupportedVersion`,
  health gates and enterprise pin/mirror policy (§1, §6).
- **Rollback is by pointer, not by deletion.** Move dist-tags, revert
  manifests, deprecate versions, pin updates; unpublishing is a last
  resort (§1, §9).
- **Installers never need root** and never edit shell startup files
  silently; they verify checksum and signature before extracting (§1,
  §5.6).
- **Verify on clean machines** — all three OSes, glibc and musl — before
  anything is promoted; containment is rehearsed each release train (§1,
  §7, §9).

The dated claims (npm token lifetime rules, Apple notarization, package
manager moderation policies, trusted-publisher expiry) carry the playbook's
`(verify)` marks — pin and verify at adoption.

## The policy pack

The skills teach the rules; the engine proves they fire.
[`lints/engine.py`](lints/engine.py) is stdlib Python 3.9+ operating on
the surfaces a CLI release actually has — GitHub Actions workflows and
channel manifests (YAML), `package.json` (JSON), install scripts (shell)
and Dockerfiles — no actionlint, zizmor, conftest, or opa binary is
needed. Every rule maps 1:1 to a playbook section and can be ported to a
workflow-policy checker (actionlint rules, zizmor, Checkov/Trivy config);
the Python harness is the gate that proves each rule actually fires.

| Rule | Fires on | Passing fixture | Playbook |
|---|---|---|---|
| `npm-no-install-scripts` | a `preinstall`/`install`/`postinstall` script in a package.json | script block without install hooks | §3.1, §13 |
| `npm-files-allowlist` | a package.json with no `files` allowlist, or an empty one | scoped non-empty allowlist | §3.1, §3.3 |
| `npm-oidc-publishing` | a publish job without `id-token: write` | trusted-publishing grants | §3.2 |
| `npm-no-publish-tokens` | `NODE_AUTH_TOKEN`/`NPM_TOKEN` in a workflow | OIDC-only publish job | §3.2, §13 |
| `release-attested` | a release step uploading assets with no checksums or signature step | checksums + cosign + SBOM | §2.2, §4, §5.1 |
| `update-manifest-signed` | a channel manifest missing `minSupportedVersion`, a signature, or a rollout percent | signed, gated manifest | §6 |
| `installer-user-safe` | an installer with sudo, rc-file edits, or an unverified download | verify-then-install, user-space | §5.6, §13 |
| `docker-nonroot` | a Dockerfile with no `USER`, or `USER root` | non-root image | §5.5 |
| `workflow-hardened` | tag-pinned or unpinned actions, missing default-deny permissions, `pull_request_target` | SHA-pinned, default-deny | §10 |
| `promotion-gated` | a workflow moving `latest`/`stable` with no verification stage | verify-then-promote | §7, §13 |

The engine's findings carry element-anchored line numbers (the
`NODE_AUTH_TOKEN` key, the tag-pinned `uses:`, the `postinstall:` script,
or the release-upload step). Directory scans read only policy files —
`.yaml`/`.yml`, `package.json`, `.sh`/`.ps1`, and `Dockerfile`; markdown,
JavaScript, and generated state are ignored. Verify the fixtures yourself:

```bash
bash scripts/check-lints.sh
```

It exits non-zero if a rule stops firing on its failing fixture or fires on
its passing fixture, and prints the rule-by-rule table above. The same
engine backs `scripts/check-examples.py`, which validates every YAML block
in the README, CONTRIBUTING, `examples/`, and the skills.

```bash
python3 scripts/check-examples.py
python3 scripts/check-skill.py
python3 -I -m unittest discover -s tests -t .
```

## Agent kit (Claude Code)

This repo carries the platform kit plane from
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook):
`.claude/agents`, `.claude/skills`, `.claude/commands`, and the
`model-routing:ollama` block in `CLAUDE.md`.

Some agents in this pack are Facta-Dev customizations of ei2 methodology
agents (https://facta.dev/products/ei2), used under their MIT license.

Verify or repair the wiring from the playbook checkout:

```
bash ai-coding-playbook/scripts/claude-kit/configure-repo.sh . --check
```

`configure-repo.sh` is idempotent, never deletes, and backs up
`.claude/settings.json` under `.claude/backups/` before any merge.

## Toolchain

The repository is built and maintained with the same code-intelligence and
token stack as the Beautiful series, installed and wired by
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook):

| Tool | Role in this repository |
| --- | --- |
| [Archify](https://github.com/tt-a1i/archify) | Generates architecture diagrams into `docs/architecture/` as explorable HTML, typed JSON and SVG exports when the pack changes structurally (regenerate from a skill install). |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Builds the queryable knowledge graph at `graphify-out/graph.json`; `/graphify` and `graphify query` answer cross-file questions. |
| [CodeGraph](https://github.com/colbymchenry/codegraph) | Indexes symbols into `.codegraph/`; `codegraph explore`, `impact` and `affected` answer structural questions before grep. |
| [RTK](https://github.com/rtk-ai/rtk) | Token-optimized shell proxy: a `PreToolUse` hook rewrites commands and `rtk gain` reports the savings. |
| [Open Code Review](https://github.com/Facta-Dev/open-code-review) | Runs the deterministic review pre-pass: `ocr delegate` selects the reviewable files and rules, and `ocr review` adds line-level findings with a per-run model tier. |
| [claudectx](https://github.com/Horilla/claudectx) | Audits what the context loads and what it costs; `npx claudectx analyze` is read-only. |
| [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp) | Optional second code graph over MCP, with the startup timeouts its large binary needs. |
| [Understand Anything](https://github.com/Egonex-AI/Understand-Anything) | Codebase-comprehension plugin: layers, guided tours and the knowledge-graph dashboard. |
| [claude-code-cli-cost-tracker](https://github.com/Facta-Dev/claude-code-cli-cost-tracker) | Stop-hook accounting: per-model token totals, with USD, land in `.claude/costs.json`. |

`scripts/hooks/knowledge-sync.sh` runs `codegraph sync` and `graphify update`
after an edit and when a response ends; `scripts/hooks/cost-sync.sh` bills the
session. The `memory-ops` rule in `.claude/rules/memory-ops.md` makes the order
explicit: CodeGraph and Graphify before grep, the repository `MEMORY.md` before
re-deriving history. The indexes and the cost file are local to the checkout and
gitignored; nothing here is imported by the product build.

Install reference and the verified versions: [`PLAYBOOK_INSTALL.md` §4.2](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_INSTALL.md#42-code-intelligence-and-token-tools) and the [playbook README §4.4](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/README.md#44-the-ai-toolchain).

## Install

Each skill is a folder under `skills/`: `devops-cli-best-practices/`,
`devops-cli-review/`, and `devops-cli-port/`. Every option below puts those
folders where your agent looks for skills. Install all three; the review and
port skills lean on the best-practices skill for the contract.

### Any agent, one command

The [`skills`](https://github.com/vercel-labs/skills) installer supports most
agents (Node 22.20 or later):

```bash
npx skills add Facta-Dev/beautiful-devops-cli
```

Add `-g` to install for your user instead of the current project, or
`-a <agent>` to pick an agent, such as `-a codex` or `-a cursor`.

### Claude Code

Install it as a plugin so updates arrive with one command:

```bash
claude plugin install beautiful-devops-cli --marketplace Facta-Dev/beautiful-devops-cli
```

Inside a session, the same thing is:

```
/plugin marketplace add Facta-Dev/beautiful-devops-cli
/plugin install beautiful-devops-cli@beautiful-devops-cli
```

This installs all three skills. They appear as
`/beautiful-devops-cli:devops-cli-best-practices`,
`/beautiful-devops-cli:devops-cli-review`,
`/beautiful-devops-cli:devops-cli-port`, though you rarely need to call them,
since they trigger on their own. To try it for one session without
installing, clone the repo and run `claude --plugin-dir ./beautiful-devops-cli`.

### OpenAI Codex

Install it as a plugin:

```bash
codex plugin marketplace add Facta-Dev/beautiful-devops-cli
codex plugin add beautiful-devops-cli@beautiful-devops-cli
```

This installs all three skills as
`beautiful-devops-cli:devops-cli-best-practices`,
`beautiful-devops-cli:devops-cli-review`, and
`beautiful-devops-cli:devops-cli-port`. The
same package works in the ChatGPT desktop app.

### GitHub Copilot

With GitHub CLI 2.90 or later:

```bash
gh skill install Facta-Dev/beautiful-devops-cli devops-cli-best-practices
gh skill install Facta-Dev/beautiful-devops-cli devops-cli-review
gh skill install Facta-Dev/beautiful-devops-cli devops-cli-port
```

This installs into the current project by default. Add `--scope user` to
install for your user, or `--agent <name>` to install for a different agent.

### Gemini CLI

```bash
gemini skills install https://github.com/Facta-Dev/beautiful-devops-cli --path skills/devops-cli-best-practices
gemini skills install https://github.com/Facta-Dev/beautiful-devops-cli --path skills/devops-cli-review
gemini skills install https://github.com/Facta-Dev/beautiful-devops-cli --path skills/devops-cli-port
```

### Cursor or anything else: copy the folder

Clone the repo and copy the three skill folders into your agent's skills
directory. Most agents now read the shared `.agents/skills/` location:

```bash
git clone https://github.com/Facta-Dev/beautiful-devops-cli
mkdir -p ~/.agents/skills
cp -R beautiful-devops-cli/skills/devops-cli-* ~/.agents/skills/
```

| Agent | User directory | Project directory |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenAI Codex | `~/.agents/skills/` | `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` or `~/.agents/skills/` | `.github/skills/` or `.agents/skills/` |
| Cursor | `~/.cursor/skills/` or `~/.agents/skills/` | `.cursor/skills/` or `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` |

Claude Code does not read `.agents/skills/`, so use its own directory or the
plugin. Restart the agent if the skill doesn't show up right away.

### claude.ai

claude.ai takes one zip per skill, with the skill folder as the zip root:

```bash
cd skills
zip -r ../devops-cli-best-practices.zip devops-cli-best-practices -x '*.DS_Store' -x '*/evals/*'
zip -r ../devops-cli-review.zip devops-cli-review -x '*.DS_Store' -x '*/evals/*'
zip -r ../devops-cli-port.zip devops-cli-port -x '*.DS_Store' -x '*/evals/*'
```

Upload each under **Customize > Skills**. Code execution must be enabled
first.

## Reviewing a release setup

Ask your agent to review a release workflow, a package layout, a channel
recipe, an install script, or an update manifest — for example "review this
publish pipeline" or "is this CLI ready to ship publicly?". The
`devops-cli-review` skill ranks credential-exposure and unverified-install
findings above style, cites `file:line` and the playbook section for every
finding, shows each fix as a small change, and ends with what the release
setup already does well.
[`examples/review-cli.md`](examples/review-cli.md) is a full worked
review of a plausible flawed release setup, marked as an example.

## Layout

```
beautiful-devops-cli/
├── .claude-plugin/
│   ├── plugin.json         Claude Code plugin manifest
│   └── marketplace.json    lets this repo act as its own marketplace
├── .agents/plugins/
│   └── marketplace.json    the same, for Codex
├── plugin.json             Codex and ChatGPT plugin manifest
├── assets/icon.png         plugin icon for Codex and ChatGPT
├── playbooks/              verbatim copies of the governing playbooks
├── skills/
│   ├── devops-cli-best-practices/   writing skill, with playbook digests in references/
│   ├── devops-cli-review/           review skill
│   └── devops-cli-port/             porting skill
├── lints/
│   ├── engine.py             the stdlib policy engine (rules + selftest)
│   └── fixtures/             one failing and one passing fixture per rule
├── scripts/
│   ├── check-skill.py        validates skills, evals, and manifests
│   ├── check-lints.sh        proves every rule in the pack fires
│   ├── check-examples.py     validates every YAML example in the docs
│   ├── examples.json         ledger for fragment and quoted blocks
│   ├── package-openai-plugin.py   builds the ChatGPT / Codex directory ZIP
│   └── hooks/                Claude Code kit hooks (cost sync, guard, graph sync)
├── examples/
│   └── review-cli.md         a full worked review of a flawed release setup
├── tests/                    the gates, tested
├── CHANGELOG.md
├── CONTRIBUTING.md
├── PRIVACY.md
└── README.md
```

## Testing the skills

`skills/*/evals/` holds one test case per skill in the layout
`claude plugin eval` reads: a baseline task on a token-based publish setup
(`devops-cli-best-practices`), a review of a flawed workflow-plus-pack
setup (`devops-cli-review`), and a port of a laptop-plus-token release
path onto the contract (`devops-cli-port`). Each case has the prompt, a
description of a good result, and one assertion per file under `graders/`.
Run a case with and without the skill from the skill's directory:

```bash
claude plugin eval . --allow-tools Write,Edit,Bash --scaffold
```

These are real model runs and are billed.

## Updating

Edit the skill, bump `version` in both `.claude-plugin/plugin.json` and
`plugin.json` (the checker fails if they differ), commit, and push. Claude
Code plugin users pick up the new version with:

```bash
claude plugin update beautiful-devops-cli
```

Codex users refresh the marketplace with:

```bash
codex plugin marketplace upgrade beautiful-devops-cli
```

Anyone who copied the folder or used an installer re-runs the install
command. Record each release in [CHANGELOG.md](CHANGELOG.md).

Validate before pushing:

```bash
python3 scripts/check-skill.py
python3 scripts/check-examples.py
bash scripts/check-lints.sh
python3 -I -m unittest discover -s tests -t .
claude plugin validate .
```

To publish a release to the ChatGPT / Codex Plugins Directory, build the
upload:

```bash
python3 scripts/package-openai-plugin.py
```

This writes `dist/beautiful-devops-cli-<version>.zip` with the manifest, the
skills and their references, the icon, the license, and the privacy policy,
but not the eval cases. Upload it at
[platform.openai.com/plugins](https://platform.openai.com/plugins) from a
verified developer account, as described in OpenAI's
[submission guide](https://developers.openai.com/plugins/deploy/submission).

## Contributing

Issues and pull requests are welcome. Every rule needs a source; see
[CONTRIBUTING.md](CONTRIBUTING.md) for how to propose a rule, report a
review false positive, or add an eval case.

## Sources and attribution

The guidance in the skills is a synthesis of
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
and the shared playbooks it depends on (a verbatim copy of each sits under
[`playbooks/`](playbooks/PLAYBOOK_DEVOPS_CLI.md)), written for this project; the digests
in `skills/devops-cli-best-practices/references/` restate the playbook in
condensed form and link back to it. Read the playbook for the full reasoning.
The skill text, the digests, the policy engine, the check scripts, and the
icon generator in this repository are MIT licensed (see [LICENSE](LICENSE)).

## Siblings

Beautiful DevOps CLI is part of the Beautiful series for the facta
playbooks, the 21 implementations of
[ai-coding-playbook](https://github.com/Facta-Dev/ai-coding-playbook):
[beautiful-android](https://github.com/Facta-Dev/beautiful-android),
[beautiful-cli](https://github.com/Facta-Dev/beautiful-cli),
[beautiful-cli-rust](https://github.com/Facta-Dev/beautiful-cli-rust),
[beautiful-desktop-gpui](https://github.com/Facta-Dev/beautiful-desktop-gpui),
[beautiful-devops](https://github.com/Facta-Dev/beautiful-devops),
[beautiful-devops-extension](https://github.com/Facta-Dev/beautiful-devops-extension),
[beautiful-devops-frontend](https://github.com/Facta-Dev/beautiful-devops-frontend),
[beautiful-devops-mobile](https://github.com/Facta-Dev/beautiful-devops-mobile),
[beautiful-electron](https://github.com/Facta-Dev/beautiful-electron),
[beautiful-extension](https://github.com/Facta-Dev/beautiful-extension),
[beautiful-go](https://github.com/Facta-Dev/beautiful-go),
[beautiful-ios](https://github.com/Facta-Dev/beautiful-ios),
[beautiful-j2ee](https://github.com/Facta-Dev/beautiful-j2ee),
[beautiful-mcp](https://github.com/Facta-Dev/beautiful-mcp),
[beautiful-nodejs](https://github.com/Facta-Dev/beautiful-nodejs),
[beautiful-python](https://github.com/Facta-Dev/beautiful-python),
[beautiful-qt](https://github.com/Facta-Dev/beautiful-qt),
[beautiful-react](https://github.com/Facta-Dev/beautiful-react),
[beautiful-react-native](https://github.com/Facta-Dev/beautiful-react-native),
[beautiful-rust](https://github.com/Facta-Dev/beautiful-rust).

The playbook is the normative 1 in the 1:n series; this repository is one of the
21 implementations, and every sibling ships the same three-skill shape.

## License

MIT. See [LICENSE](LICENSE).
