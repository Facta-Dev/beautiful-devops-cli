# Credits

This repository carries a provenance ledger for components adapted from
upstream methodology sources, mirroring the per-skill `CREDITS.md`
convention under `.claude/skills/*/CREDITS.md`.

| Component | Source (package / methodology) | License | Customization |
| --- | --- | --- | --- |
| `.claude/agents/core/channel-listing-optimizer.md` | [ei2](https://facta.dev/products/ei2) `agents/gtm-write-seo-geo-content` package — GTM Write SEO + GEO Content Archetype (research-then-write modes, the pre-writing research gate, the quotable content-block unit, E-E-A-T honesty rules, the verification checklist walked with quoted Pass/Fail/Missing evidence), with the `agents/gtm-research-keywords` package — GTM Research Keywords Archetype (mine real user language, validate with qualitative signals only, cluster per listing field) | MIT (Copyright (c) 2026 Facta Knowledge Database) | Facta-Dev customized the ei2 GTM content and keyword methodologies for beautiful-devops-cli (https://facta.dev/products/ei2): content pages become this pack's distribution-channel listings (npm, GitHub Releases, Homebrew, WinGet, apt/rpm, Docker, installer docs) grounded in `playbooks/PLAYBOOK_DEVOPS_CLI.md` (§3.1, §3.3, §5–§6, §11, §13–§14), page-type frameworks become the pack's eight listing surfaces, web-page word counts and ei2 plumbing are dropped, and the output contract is the pack's [BLOCK]/[WARN]/[OK] findings list with artifact anchors and the smallest fix. |
