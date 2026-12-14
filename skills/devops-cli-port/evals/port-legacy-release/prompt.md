---
tags: [devops-cli-port]
max_turns: 45
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Here is how @acme/tfcli actually ships today: NOTES.md is the real runbook,
and publish.yml is what we run "from CI" (it still holds the token
handoff). Port this release pipeline onto the release contract: trusted
publishing, the package layout, the installer, the channels, the update
manifest, and the rollback story. Port the behaviors first. Write
PORTING.md per the layout in the port skill and bring the ported artifacts
into files/ next to the sources.

Input files: NOTES.md, .github/workflows/publish.yml
