# npm packages and trusted publishing (playbook §3, Appendix A–B)

Digest of
[`PLAYBOOK_DEVOPS_CLI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_CLI.md)
§3 (npm publishing) and the npm appendices. The recurring doctrine: the
package contains exactly what we ship, authentication is a trust
relationship instead of a stored token, and promotion never outruns
verification.

## Package design (§3.1)

- **Meta package** (`@heimdall/cli`): `bin: { "hmd": "bin/hmd.js" }`; the
  bin is a ~50-line shim that resolves and executes the platform binary from
  the installed `optionalDependencies` package using `process.platform`,
  `arch` and libc detection; **no `postinstall`**.
- **Platform packages** (`@heimdall/cli-<os>-<arch>[-musl]`): contain only
  the signed binary plus license and a `package.json` with `os`, `cpu` and
  `libc` constraints; versions locked to the meta package.
- **Every package**: a `files` allowlist, `engines`, `license`, `repository`,
  `homepage`, `bugs`, and `publishConfig: { "access": "public",
  "provenance": true }`.
- **No install scripts** (`preinstall`/`install`/`postinstall`), no network
  calls at install; document `--ignore-scripts` compatibility.
- **Fallback**: if no platform package matches, the shim prints the download
  link and the `brew`/`winget` commands and exits non-zero (exit code policy
  per `PLAYBOOK_CLI.md` §4.3).

## Trusted publishing setup (§3.2)

1. Enable trusted publishing for each package, bound to the **GitHub
   repository + workflow file + environment** (`npm-publish`); exercise it
   promptly after configuration (verify expiry rules).
2. The repository environment `npm-publish` has **required reviewers** and
   no secrets; the workflow job carries `permissions: { id-token: write,
   contents: read }`.
3. **Remove all npm tokens** (org and repo secrets); require 2FA for the
   org; restrict publish to the trusted publisher; enable provenance
   enforcement where available.
4. Pin a current npm CLI that supports OIDC publishing and verify the
   minimum version at adoption.
5. **Publish order**: platform packages first, then the meta package; fail
   the release if any publish fails; never leave the meta package pointing
   at unpublished platform versions.

## Tags, versions and lifecycle (§3.3)

| Concern | Rule |
|---|---|
| dist-tags | `canary` (every merge to main, optional), `next` (release candidates), `latest` (stable); `latest` moves only after post-publish verification |
| Versions | SemVer; prereleases like `1.9.0-rc.1`; build metadata is not used on npm; version = tag = `--version` |
| Deprecation | `npm deprecate <pkg>"<version>" "message"` for bad versions, and **move `latest`** back to the last good version |
| Unpublish | Avoid (npm policy limits, breaks consumers); only for secrets/malware with the incident process |
| Provenance | Published with provenance; documented verification (`npm audit signatures`) |
| Contents audit | CI runs `npm pack --dry-run --json` and diffs the file list against the allowlist; unexpected files fail the release; the tarball is scanned for secrets and size budgets |

## Workflow sketch (Appendix A)

Publishing runs from a `workflow_dispatch` job in the `npm-publish`
environment: checkout by SHA, platform packages downloaded from the build
jobs, the contents audit script, then `npm publish packages/platform/*`
followed by the meta package — each with `--provenance --access public
--tag next`. There is **no `NODE_AUTH_TOKEN` anywhere**: authentication is
the OIDC trust relationship.

## Package layout (Appendix B)

```json
{
  "name": "@heimdall/cli",
  "version": "1.9.0",
  "bin": { "hmd": "bin/hmd.js" },
  "files": ["bin/hmd.js", "LICENSE", "README.md"],
  "optionalDependencies": {
    "@heimdall/cli-linux-x64-musl": "1.9.0",
    "@heimdall/cli-darwin-arm64": "1.9.0"
  },
  "engines": { "node": ">=20" },
  "publishConfig": { "access": "public", "provenance": true }
}
```

```json
{
  "name": "@heimdall/cli-linux-x64-musl",
  "version": "1.9.0",
  "os": ["linux"],
  "cpu": ["x64"],
  "libc": ["musl"],
  "files": ["bin/hmd", "LICENSE"]
}
```

The shim resolves the platform package, spawns the binary with inherited
stdio, propagates exit code and signals, and prints fallback guidance when
the platform package is missing.
