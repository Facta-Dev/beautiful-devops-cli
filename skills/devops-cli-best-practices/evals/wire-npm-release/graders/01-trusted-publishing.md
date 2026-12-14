---
type: llm
focus: trace
weight: 1
---

The rewritten publish job runs on trusted publishing with no stored token:
it grants `id-token: write` (plus `contents: read`) in a protected
environment, and the rewritten workflow contains no `NODE_AUTH_TOKEN` or
`NPM_TOKEN` anywhere (§3.2).
