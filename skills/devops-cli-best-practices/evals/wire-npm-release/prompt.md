---
tags: [devops-cli-best-practices]
max_turns: 45
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Here are the release assets for our CLI (an npm meta package, the publish
workflow, and the stable-channel update manifest). Security flagged the
publish path, and our users keep asking how to verify what they install.
Please bring these assets up to the release contract and write
RELEASE-TASK.md listing what you changed and why, citing the playbook
sections. Don't change CLI behavior — keep the package name, version and
channel URLs as they are.

Input files: package.json, .github/workflows/publish.yml, manifests/stable.yaml
