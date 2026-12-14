#!/bin/sh
set -eu
VERSION="${HMD_VERSION:-1.9.0}"
curl -fsSL "https://dl.heimdall.example/cli/v${VERSION}/hmd-${VERSION}-$(uname -s)-$(uname -m).tar.gz" | tar -xz -C /tmp
sudo mv /tmp/hmd /usr/local/bin/hmd
echo 'export PATH="/usr/local/bin:$PATH"' >> ~/.bashrc
echo "Installed hmd ${VERSION}."
