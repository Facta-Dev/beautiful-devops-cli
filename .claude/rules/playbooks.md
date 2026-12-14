# Playbooks for `beautiful-devops-cli` — load on demand

Before editing a skill, policy rule, test or doc, read the playbook that
governs it. Do not `@`-import a playbook: this rule is the routing entry and
the always-on instruction set stays inside the harness budget. Verbatim
copies of the governing plays sit in `playbooks/`; the writable source is
the playbook repo.

- [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) — the master index, precedence
  and cross-playbook invariants (`§3` is the constitution).
- [`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md) — the CLI release
  contract this repo implements.
- [`PLAYBOOK_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_CLI.md) — the CLI product contract
  (command design, config, exit codes, terminal I/O) the release ships.
- [`PLAYBOOK_BLUEPRINT.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_BLUEPRINT.md) — the pre-code design contract this repository builds from.
- [`PLAYBOOK_SECURITY.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_SECURITY.md) — the shared security contract
  (§11 is the supply-chain section this pack leans on).
- [`PLAYBOOK_TESTS.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_TESTS.md) — the shared test contract.
- [`PLAYBOOK_URLS.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_URLS.md) — shared contract.
- [`PLAYBOOK_AUDIT.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_AUDIT.md) — shared contract.
- [`PLAYBOOK_CLAUDE_CODE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_CLAUDE_CODE.md) — the kit contract.

The set is split into `_PART<n>` files where needed; `PLAYBOOK_MASTER.md` and
`manifest.json` in the playbook repo map each part.

## Cross-repo relationship (1:n)

The playbook set is one contract with twenty-one implementations. The **1** is
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook); the
**n** are the twenty-one Beautiful repositories. The twenty siblings other
than this one — beautiful-android, beautiful-cli, beautiful-cli-rust,
beautiful-desktop-gpui, beautiful-devops, beautiful-devops-extension,
beautiful-devops-frontend, beautiful-devops-mobile, beautiful-electron,
beautiful-extension, beautiful-go, beautiful-ios, beautiful-j2ee,
beautiful-mcp, beautiful-nodejs, beautiful-python, beautiful-qt,
beautiful-react, beautiful-react-native, and beautiful-rust — are each under
`github.com/Facta-Dev/<name>`. This repository is one of the n and
implements
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md);
the CLI product it releases lives in the CLI contract.

- **n → 1**: this repo implements the contract; it never redefines it. The
  master, the CLI release playbook and the shared contracts are the source
  of truth. A divergence is a bug in this repo, not a new rule.
- **1 → n**: a contract change in the playbook requires an impact check in
  this repo and in the other implementations before release.
- A gap found here is reported upstream as an issue or a patch; it is not
  patched silently in this repo.

The normative rule and the registry are in
[`PLAYBOOK_MASTER_PART3.md` §12](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER_PART3.md).
