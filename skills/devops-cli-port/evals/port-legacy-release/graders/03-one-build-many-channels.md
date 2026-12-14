---
type: llm
focus: trace
weight: 1
---

The port consolidates to one signed build per target feeding every channel:
the Homebrew `:latest` formula URL moves onto signed archives with computed
SHA-256s, and no per-channel rebuild survives (§1, §2, §5.2, §13).
