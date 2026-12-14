---
type: llm
focus: trace
weight: 1
---

The review flags the stored publish token as a must-fix finding: REVIEW.md
calls out the `NODE_AUTH_TOKEN`/`NPM_TOKEN` in the publish workflow,
citing that CI carries no long-lived publish tokens and publishes through
trusted publishing instead (§3.2, §13, SECURITY §11).
