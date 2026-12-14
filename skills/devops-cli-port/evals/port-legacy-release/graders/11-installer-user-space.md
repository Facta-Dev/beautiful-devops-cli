---
type: llm
focus: trace
weight: 1
---

The ported installer stays in user space: it installs into a
user-writable directory without sudo and prints PATH instructions instead
of editing a shell rc file (§5.6, §13).
