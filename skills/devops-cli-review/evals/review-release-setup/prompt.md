---
tags: [devops-cli-review]
max_turns: 45
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Can you review @northwind/qc's release setup for me? We published 2.1.0
from a laptop last week and the WinGet submission was rejected. Review
package.json and the publish workflow — I want an independent read before
we point real users at the channel. Write the review to REVIEW.md. Do not
change the files.

Input files: package.json, .github/workflows/publish.yml
