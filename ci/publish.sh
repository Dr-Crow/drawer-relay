#!/usr/bin/env bash
set -euo pipefail
: "${GH_TOKEN:?Restricted release token required}"
python3 ci/guard.py
version="$(python3 ci/version.py)"
test "$(git rev-parse HEAD)" = "$(git rev-parse "refs/tags/$CIRCLE_TAG^{commit}")"
cd dist/release
apk="Drawer-Relay-$version.apk"
test -f "$apk" && test -f SHA256SUMS
test "$(sha256sum "$apk")" = "$(cat SHA256SUMS)"
gh release create "$CIRCLE_TAG" "$apk" SHA256SUMS --repo "$DR_REPO" --verify-tag \
    --title "Drawer Relay $version" --generate-notes
