# Release plan for Drawer Relay

The included .circleci/config.yml only builds, tests and stores a test APK with SHA256SUMS when CircleCI is connected. The tagged publication workflow in .circleci/config.yml.example remains inactive. No remote repository, CircleCI project, release key or GitHub release is configured. The command below runs locally without connecting to CircleCI or GitHub.

    bash ci/build.sh check

The check job builds a test APK and checksum. Run it on ordinary branches without secrets. Never distribute that automatically generated test identity as a stable public update. The public route is designed for protected vX.Y.Z tags, a dedicated signing job and a separate GitHub release job.

### Local release rehearsal

    python3 tests/rehearse_release.py

This copies the source into a temporary directory, generates a disposable two-day signing certificate, runs the tag-gated release build, verifies the actual certificate, and passes the staged APK and SHA256SUMS to the fake Git and GitHub CLI exercise. The test key and sample are discarded. The rehearsal uses no remote repository or GitHub authentication.

## Before activation

1. Choose the GitHub owner, repository, visibility and open-source license. Review use of Google branding. For a public release consider independent artwork and a distinct application ID. Changing the ID requires adjusting Java resource packages, widget configuration, tests and the optional ADB guide. Review the Accessibility disclosure, privacy policy, distribution rules and hardware tests first.
2. Select a durable production signing key and keep an offline backup. Do not use either workspace test identity. A differently signed public build cannot upgrade this private APK. With the same package name, restore the old provider before uninstalling the private build. Increase versionCode and change versionName on each release.
3. Protect the release tag pattern, CI config and release scripts. Require review of the tagged commit. Restrict CircleCI contexts to trusted maintainers and release tags on this one repository. Never expose contexts to forks or untrusted changes. A check inside the repository alone cannot enforce access to credentials.
4. Both restricted contexts require DR_REPO as owner/repository and DR_PUBLIC_CERT_SHA256 as 64 lowercase hex digits. Only drawer-relay-sign uses DR_P12_BASE64 and DR_P12_PASSWORD for a single-key PKCS12 with matching store and key passwords. Only drawer-relay-publish uses GH_TOKEN with release write access for that repository. No secrets go in source, logs, caches or artifacts.
5. Review and pin executor images and dependency versions. Verify SDK licenses and tools in the target environment. Validate both configs with the CircleCI CLI. Replace the build-only config with the release example only after approval. Use an approved test destination for the first full run. Test the actual GitHub tag checkout and restricted context behavior in CircleCI before public distribution.

## Release behavior

The check job runs the offline routing, service, icon, release and mock publication tests, compiles the APK and checks the manifest and signature. The sign job rebuilds only on a matching tag, validates the protected destination and compares the actual signer fingerprint with the approved public fingerprint. Only dist/release passes to the publishing workspace. The publish job checks the tag commit and checksum before asking the GitHub CLI to create a release with the APK and SHA256SUMS. It does not overwrite existing releases.

## Local replay limits

The 0.7.0 local checks covered YAML parsing and job dependencies, shell syntax, app compilation and signing, and a separate end-to-end disposable release rehearsal with simulated Git and GitHub CLI calls. No real remote release, production signing, CircleCI schema validation, runner image or GitHub credential was tested. The Android runtime still needs the checks in [the device checklist](docs/ACCEPTANCE.md).
