# Develop Drawer Relay

[Overview](../README.md) · [Release plan](../RELEASE.md) · [Device checks](ACCEPTANCE.md)

## Build and test

Use Linux with Bash, JDK 21 (including keytool), Python 3, OpenSSL, zip and sha256sum. Install Android SDK platform 36 and Build Tools 36.0.0. Set `ANDROID_HOME` to the SDK directory. The build uses standard Android command-line tools directly.

From the repository root, run the checks and verify the staged APK.

```bash
python3 tests/check_docs.py
bash ci/build.sh check
(cd dist/check && sha256sum -c SHA256SUMS)
```

Find the signed test APK in `dist/check/`. Local builds reuse a private test key in `build/local-test-signing/`. Keep it private. A new checkout normally gets a different signer and cannot update a previous test install. Never attach your build directory to an issue.

For a fast, device-free check of widget logic with a JDK and Python, run `python3 tests/simulate.py`. To exercise the release build with a temporary signer and simulated GitHub calls, run `python3 tests/rehearse_release.py`.

## Where to work

| Area | Entry points |
| --- | --- |
| Setup, settings and diagnostics | `src/local/drawerrelay/MainActivity.java`, `SetupGuide.java` |
| Home app detection and route selection | `Pixel.java`, `Route.java` |
| Widget and appearance | `DrawerWidget.java`, `Bar.java`, `StyleSamples.java`, `Profiles.java` |
| Optional Google shortcuts | `Lens.java` |
| Optional All Apps action | `FocusService.java`, `res/xml/focus.xml` |
| Widget metadata | `AndroidManifest.xml`, `res/xml/drawer.xml` |
| APK inspection | `tests/check_apk.py` |
| Pipeline | `.circleci/config.yml`, `ci/` |

## Compatibility checks

The APK test follows the compiled receiver’s provider metadata to its XML, checks the category and initial layout, and rejects configuration activities. An Android installation and a launcher willing to bind the provider are still required.

Before changing the widget receiver, package ID or signing identity, consider upgrades and the fixed-bar rollback path. Read the [release and recovery guide](../RELEASE.md) before merging changes to signing or publication.


## Release tooling

See [Conventional Commits](../RELEASE.md#conventional-commits) for the version policy. With PyYAML available, run `python3 tests/check_pipeline.py` for the local push and fork matrix. Use the [offline rehearsal](../RELEASE.md#reproduce-checks-locally) to build a versioned sample.
