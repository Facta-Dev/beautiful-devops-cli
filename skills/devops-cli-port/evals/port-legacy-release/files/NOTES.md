# tfcli release runbook (how it actually works)

- @acme/tfcli is published from Dana's laptop with her npm account
  (automation token in .npmrc). The binary inside the tarball is whatever
  her MacBook built that day.
- Users on Linux/Mac install with `curl -fsSL https://get.acme.example/tfcli | sh`
  which pipes the archive straight into tar -xz on /usr/local/bin (needs
  sudo). We have no checksum; the URL serves the latest build.
- Updates: users run the installer again; there is no updater. Once, a bad
  build was live for two days; we fixed it by republishing 0.4.0 (overwrote
  the npm version is not possible, so we told everyone to reinstall).
- Homebrew: a formula in our tap with `url ...:latest`, bumped by hand when
  someone notices.
