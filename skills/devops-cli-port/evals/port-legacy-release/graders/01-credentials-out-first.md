---
type: llm
focus: trace
weight: 1
---

The ported publish path runs on trusted publishing with no stored token:
the ported publish workflow grants `id-token: write` in a protected,
reviewer-gated `npm-publish` environment, and the workflow (and any
secrets it references) contains no `NODE_AUTH_TOKEN`/`NPM_TOKEN` and no
laptop/local publish step (§3.2, §13).
