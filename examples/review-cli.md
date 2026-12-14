<!-- Example artifact. This is a full worked review produced with the
     devops-cli-review skill on a deliberately flawed, plausible CLI release
     setup (one publish workflow, one package.json, one channel manifest, and
     an install script — the kind of input in
     skills/devops-cli-review/evals/). It shows the report shape and the
     ranking, not a review of code that exists in this repo. The YAML and
     JSON blocks quote the reviewed files and are deliberately
     non-compliant; they carry skip reasons in scripts/examples.json. -->

# Review: `tfcli` release setup (`publish.yml`, `package.json`, `manifests/stable.yaml`)

Scope: one publish workflow, the npm meta package manifest, the
stable-channel update manifest, and the CDN install script for `tfcli`
0.4.0+. Reviewed against
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md);
`§N` cites its sections. The policy engine (`python3 lints/engine.py`) was
run on the workflow and the package manifest; every engine report appears as
a finding below. No files were modified.

Verdict: **not shippable in this state.** Finding 1 is a stored publish
token wired into CI, and 2–3 mean a user cannot verify (or safely install)
a single artifact. The manifest findings block the whole update system; fix
them before inviting anyone onto a channel.

## Must fix

### 1. A long-lived npm token is wired into CI — `publish.yml:9` (§3.2, §13)

```yaml
env:
  NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm publish --access public
```

A stored `NPM_TOKEN` both leaks a long-lived credential into CI and
bypasses the stronger OIDC path (the engine's `npm-no-publish-tokens` rule
reports the token, `workflow-hardened` reports the tag-pinned checkout and
the missing default-deny permissions). Fix: enable **trusted publishing**
on the package bound to this repo + workflow + an `npm-publish`
environment with required reviewers, grant the job `id-token: write`,
remove the token from CI (and rotate it — it has been read), and pin the
checkout by SHA:

```yaml
name: publish-npm
on: { workflow_dispatch: { inputs: { version: { required: true } } } }
permissions: {}
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: npm-publish
    permissions: { contents: read, id-token: write }
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
      - run: ./scripts/audit-package-contents.sh
      - run: npm publish packages/meta --provenance --access public --tag next
```

### 2. The npm package downloads a binary at install time — `package.json:5-7` (§3.1, §13)

```json
{
  "name": "@acme/tfcli",
  "version": "0.4.0",
  "bin": { "tfc": "bin/tfc.js" },
  "scripts": {
    "postinstall": "node scripts/download-binary.js"
  }
}
```

An install-script downloader is the supply-chain row of §13 — it breaks
`--ignore-scripts`, runs unvetted code on every user's machine, and hides
the package's real contents (the engine's `npm-no-install-scripts` rule
reports the script; `npm-files-allowlist` reports the missing allowlist).
Fix: build **per-platform packages** carrying the signed binary plus
license with `os`/`cpu`/`libc` constraints, lock their versions to the meta
package, and let the ~50-line shim resolve the platform binary — no
install scripts, no network at install (§3.1, Appendix B).

### 3. Nothing verifies what users install — `install.sh:1-6` (§4, §5.6, §13)

The install script pipes a latest-build archive straight from the CDN into
`tar` on `/usr/local/bin` with `sudo`, and never checks a byte: no
checksum, no signature. That is the `curl | sh` anti-pattern row (§13) and
it defeats §4's user-verifiable artifacts (the engine's
`installer-user-safe` rule reports the sudo, the unverified download, and
the rc edit). Fix: compute the URL from a pinned version, `sha256sum -c`
the downloaded checksum, `cosign verify-blob` the bundle, extract into
`~/.local/bin`, and print the PATH instructions instead of editing rc
files — never sudo (§5.6, Appendix D).

## Should fix

### 4. The update manifest is neither signed nor gated — `manifests/stable.yaml:1-10` (§6)

```yaml
channel: stable
version: 0.4.0
platforms:
  darwin-arm64:
    url: https://dl.acme.example/tfcli/0.4.0/tfcli-0.4.0-darwin-arm64.tar.gz
    sha256: 2e6b9c1d4a8f0b3e5c7d9a1b3f5e7c9a0d2b4f6e8a0c3d5b7f9a1c3e5d7b9f0
```

The manifest has no `minSupportedVersion`, no rollout percentage, and no
signature. An unsigned manifest is an attacker-writable feed; without the
min-supported gate a broken old client can never be forced off (§6, §13;
the engine's `update-manifest-signed` rule reports all three). Fix:

```yaml
channel: stable
version: 0.4.0
notes: "First gated release."
minSupportedVersion: 0.2.0
signature: ed25519:<manifest-signature>
rollout:
  percent: 0
platforms:
  darwin-arm64:
    url: https://dl.acme.example/tfcli/0.4.0/tfcli-0.4.0-darwin-arm64.tar.gz
    sha256: 2e6b9c1d4a8f0b3e5c7d9a1b3f5e7c9a0d2b4f6e8a0c3d5b7f9a1c3e5d7b9f0
```

signed with the release manifest key, rolled out by cohort with health
gates (§6).

### 5. Promotion is not gated on verification — `publish.yml` (§3.3, §7)

The workflow publishes straight to the default tag with no post-publish
verification job between publish and `latest`. §3.3 and §7: `latest`/`stable`
move only after the channel verification job installs and smoke-tests from
each channel on clean runners. Fix: publish with `--tag next`, run
`verify_channels`, then promote, and keep the promote step in the gated
workflow the engine can check (`promotion-gated`).

## Consider

### 6. Reserve the names before the first public release (§10, D12)

`@acme/tfcli` has no matching reservations on the other registries touched
by this setup (the Homebrew tap org, the WinGet identity, the container
repo). Reserve the scope and matching names before inviting users, and
document the only official install commands (§10).

## What the release setup already does well

- The publish runs inside CI at all — a workflow exists, which is the
  starting point for the trusted-publishing flip (finding 1) rather than
  nothing.
- The update manifest carries per-platform SHA-256 hashes already, so the
  signing flip (finding 4) completes it rather than starting it.
- The package bin is a shim entry (`bin/tfc.js`), which is the right
  anchor for the per-platform split in finding 2.
