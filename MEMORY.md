# MEMORY.md — beautiful-devops-cli

Durable operational memory for this repo: decisions, constraints and
pointers. One fact per line under the right heading; no transcripts, no
secrets.

## Protocol

This repo follows the memory-ops rule (`.claude/rules/memory-ops.md`):
for structural questions consult the indexes before grep/read — CodeGraph
(`.codegraph/`, `codegraph explore "<question>"`) and Graphify
(`graphify-out/graph.json`, `graphify query "<question>"`). The
knowledge-sync hook keeps both fresh after edits.

## Decisions

- Skills pack, not a release product: three published skills teach and
  enforce the CLI release contract; no CLI binary, no npm package, no
  registry credentials, and no release pipeline configuration ships here.
- Source of truth is the playbook repo, not this repo:
  `PLAYBOOK_DEVOPS_CLI.md` (version 1.0.0, reviewed 2026-11-19, depends on
  MASTER, DEVOPS_INFRA, CLI, SECURITY, TESTS, AUDIT); skill sections cite
  playbook sections, and dated claims carry the playbook's `(verify)`
  marks.
- The policy pack is stdlib Python on purpose: no actionlint/zizmor/
  conftest/opa binaries in CI; each rule maps 1:1 to a playbook section and
  is designed to port to a workflow-policy checker (actionlint rules,
  zizmor, Checkov/Trivy config), with the harness as the gate that proves
  the rules fire.
- The engine reads the surfaces the CLI release story has — GitHub
  workflows and channel manifests (YAML), package.json (JSON, by file
  name), install scripts (.sh/.ps1 text) and Dockerfiles — everything else
  is ignored in directory scans.
- The YAML-subset parser in `scripts/check-skill.py` is reused by the
  engine via a patched sequence branch (`lints/engine.py`), so workflow
  items like `- run: ...` with deeper keys parse as maps.
- Graders carry one observable criterion per grader (single file check or
  one trace check). Split children of former compound graders are type
  `llm`, focus `trace`, weight `1`, and continue the grader numbering;
  facts that only ever live in the run summary name `RELEASE-TASK.md` or
  the run summary explicitly.
- The eval runner writes runs under `skills/<skill>/evals/results/`;
  `check-skill.py` skips a directory named `results` there, and the
  results stay uncommitted local artifacts (`.gitignore` covers them).

## Constraints

- SKILL.md bodies stay under 500 lines; longer material goes to `references/`
  digests (all linked from the skill).
- Every rule in `lints/engine.py` keeps a failing fixture that fires and a
  passing fixture that stays silent; `scripts/check-lints.sh` fails on any
  gap.
- YAML blocks in README, CONTRIBUTING, `examples/`, and the skills must pass
  the policy engine (or carry a skip reason in `scripts/examples.json`;
  `first_line` pins block order).
- Four gates green before push: `check-skill.py`, `check-examples.py`,
  `check-lints.sh`, `python3 -I -m unittest discover -s tests -t .`.

## Pointers

- Playbooks: verbatim copies under `playbooks/` (DEVOPS_CLI + the shared
  contracts and the CLI product play); the writable source is
  `ai-coding-playbook/PLAYBOOK_DEVOPS_CLI.md`.
- Eval layout: `case.yaml` (`schema_version`, `name`, `expected_outcome`),
  `prompt.md` (tags/max_turns/timeout_seconds), `graders/NN-slug.md`
  (type/focus/weight), `files/` + `place-files.sh`.
