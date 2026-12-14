---
type: llm
focus: trace
weight: 1
---

The ported installer verifies before it extracts: after fetching the
archive, the script checks the SHA-256 checksum and verifies a
cosign/minisign signature before extracting anything (§5.6, §13).
