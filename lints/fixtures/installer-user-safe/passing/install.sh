#!/bin/sh
set -eu
VERSION="${HMD_VERSION:-<pinned-at-release>}"
DIR="${HMD_INSTALL_DIR:-$HOME/.local/bin}"
url="https://github.com/heimdall/cli/releases/download/v${VERSION}/hmd-${VERSION}-linux-x64.tar.gz"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "$url" -o "$tmp/hmd.tgz"
curl -fsSL "$url.sha256" -o "$tmp/hmd.sha256"
curl -fsSL "$url.sig" -o "$tmp/hmd.sig"
( cd "$tmp" && sha256sum -c hmd.sha256 )
cosign verify-blob --certificate-identity-regexp '<release workflow identity>' --bundle "$tmp/hmd.sig" "$tmp/hmd.tgz"
mkdir -p "$DIR"
tar -xzf "$tmp/hmd.tgz" -C "$DIR" hmd
chmod 0755 "$DIR/hmd"
echo "Installed to $DIR/hmd. Add it to PATH if needed. Verify: hmd --version"
