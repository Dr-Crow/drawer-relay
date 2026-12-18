#!/usr/bin/env bash
set -euo pipefail
: "${ANDROID_HOME:?Android SDK directory required}"
tools="$ANDROID_HOME/build-tools/36.0.0"
if [[ -x "$tools/apksigner" && -x "$tools/aapt2" ]]; then
    exit 0
fi
manager="$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
if [[ ! -x "$manager" ]]; then
    manager="$(command -v sdkmanager || true)"
fi
if [[ ! -x "$manager" ]]; then
    echo "Android command-line tools are missing" >&2
    exit 1
fi
"$manager" --sdk_root="$ANDROID_HOME" "build-tools;36.0.0"
test -x "$tools/apksigner" && test -x "$tools/aapt2"
