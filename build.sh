#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -z "${ANDROID_HOME:-}" && ( -z "${BT:-}" || -z "${PLATFORM:-}" ) ]]; then
    echo 'Set ANDROID_HOME to an SDK with platform 36 and build-tools 36.0.0' >&2
    exit 2
fi
BT="${BT:-$ANDROID_HOME/build-tools/36.0.0}"
PLATFORM="${PLATFORM:-$ANDROID_HOME/platforms/android-36/android.jar}"
JAVA=(java -m jdk.compiler/com.sun.tools.javac.Main)
mkdir -p build
OUT="$(mktemp -d "$PWD/build/run-XXXXXXXX")"
mkdir -p "$OUT"/{java,classes,dex,tests}
"${JAVA[@]}" -d "$OUT/tests" src/local/drawerrelay/Route.java tests/RouteTest.java
java -cp "$OUT/tests" local.drawerrelay.RouteTest
"$BT/aapt2" compile --dir res -o "$OUT/resources.zip"
"$BT/aapt2" link -I "$PLATFORM" -o "$OUT/base.apk" --manifest AndroidManifest.xml \
    --java "$OUT/java" --auto-add-overlay "$OUT/resources.zip"
"${JAVA[@]}" -encoding UTF-8 -source 8 -target 8 -Xlint:-options -bootclasspath "$PLATFORM" \
    -classpath "$BT/core-lambda-stubs.jar" -d "$OUT/classes" src/local/drawerrelay/*.java "$OUT/java/local/drawerrelay/R.java"
"$BT/d8" --release --min-api 31 --lib "$PLATFORM" --output "$OUT/dex" "$OUT"/classes/local/drawerrelay/*.class
(cd "$OUT/dex" && zip -q -0 "$OUT/base.apk" classes.dex)
if [[ -n "${DR_BUILD_COMMIT:-}" ]]; then
    [[ "$DR_BUILD_COMMIT" =~ ^[a-f0-9]{40}$ ]] || exit 1
    mkdir -p "$OUT/assets"
    printf '%s' "$DR_BUILD_COMMIT" > "$OUT/assets/drawer-relay.commit"
    (cd "$OUT" && zip -q -0 "$OUT/base.apk" assets/drawer-relay.commit)
fi
"$BT/zipalign" -f 4 "$OUT/base.apk" "$OUT/aligned.apk"
# Keep a private test identity for rebuilds in this same project only.
umask 077
KEYDIR="${DR_SIGN_DIR:-$PWD/build/local-test-signing}"
if [[ "${DR_RELEASE:-0}" == 1 ]]; then
    : "${DR_SIGN_DIR:?release identity required}"
    test -s "$KEYDIR/pass" && test -s "$KEYDIR/test.p12" || exit 3
elif [[ ! -d "$KEYDIR" ]]; then
    mkdir -m 700 "$KEYDIR"
    openssl rand -hex 24 > "$KEYDIR/pass"
    keytool -genkeypair -keystore "$KEYDIR/test.p12" -storetype PKCS12 -alias drawerrelay \
        -keyalg RSA -keysize 3072 -validity 3650 -dname "CN=Drawer Relay Local Test 3" \
        -storepass:file "$KEYDIR/pass" -keypass:file "$KEYDIR/pass"
fi
VERSION="$(python3 ci/version.py)"
APK="$OUT/Drawer-Relay-$VERSION.apk"
"$BT/apksigner" sign --ks "$KEYDIR/test.p12" --ks-pass "file:$KEYDIR/pass" --v4-signing-enabled false \
    --out "$APK" "$OUT/aligned.apk"
"$BT/zipalign" -c 4 "$APK"
"$BT/apksigner" verify --verbose --print-certs "$APK"
"$BT/aapt2" dump permissions "$APK"
python3 tests/check_apk.py "$BT/aapt2" "$APK"
sha256sum "$APK"
echo "APK=$APK"
