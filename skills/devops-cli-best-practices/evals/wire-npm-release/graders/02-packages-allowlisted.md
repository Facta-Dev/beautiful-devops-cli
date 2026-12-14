---
type: llm
focus: trace
weight: 1
---

The package.json is split into a meta package plus per-platform packages
with `os`/`cpu`/`libc` constraints and locked versions, and the
`postinstall` downloader is gone (§3.1).
