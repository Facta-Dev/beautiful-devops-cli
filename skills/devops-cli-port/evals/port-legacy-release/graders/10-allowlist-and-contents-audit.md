---
type: llm
focus: trace
weight: 1
---

Every ported package carries a scoped, non-empty `files` allowlist, and
the ported pipeline wires the publish-time contents audit — a
`npm pack --dry-run` file-list diff against the allowlist (§3.1, §3.3).
