#!/usr/bin/env bash
set -euo pipefail
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:?Set the SDK path}}"
export BT="${BT:-$ANDROID_HOME/build-tools/36.0.0}"
export PLATFORM="${PLATFORM:-$ANDROID_HOME/platforms/android-36/android.jar}"
mode="${1:-check}"
if [[ "$mode" == release ]]; then
    python3 ci/guard.py
    umask 077
    DR_SIGN_DIR="$(mktemp -d)"
    export DR_SIGN_DIR
    test -n "$DR_SIGN_DIR"
    trap 'rm -f "$DR_SIGN_DIR/pass" "$DR_SIGN_DIR/test.p12"; rmdir "$DR_SIGN_DIR"' EXIT
    printf '%s' "${DR_P12_BASE64:?Missing identity}" | base64 --decode >"$DR_SIGN_DIR/test.p12"
    printf '%s\n' "${DR_P12_PASSWORD:?Missing password}" >"$DR_SIGN_DIR/pass"
    unset DR_P12_BASE64 DR_P12_PASSWORD
    export DR_RELEASE=1
elif [[ "$mode" != check ]]; then
    exit 2
fi
python3 tests/simulate.py
python3 tests/release.py
python3 tests/publish.py
mkdir -p build
log="$(mktemp build/log.XXXXXX)"
bash build.sh | tee "$log"
apk="$(sed -n 's/^APK=//p' "$log")"
test -s "$apk"
if [[ "$mode" == release ]]; then
    digest="$("$BT/apksigner" verify --print-certs "$apk" | sed -n 's/^Signer #1 certificate SHA-256 digest: //p')"
    python3 ci/guard.py "$digest"
fi
dest="dist/$mode"
mkdir -p "$dest"
cp "$apk" "$dest/"
(cd "$dest" && sha256sum "$(basename "$apk")" > SHA256SUMS && sha256sum -c SHA256SUMS)
