# CircleCI and semantic-release

[Project overview](README.md) · [Build locally](docs/DEVELOPMENT.md) · [Device checks](docs/ACCEPTANCE.md)

## Push-only project

Use the existing **Dr-Crow** CircleCI organization. Check the org identity before adding a project. The target is the public GitHub repository **Dr-Crow/drawer-relay**. Use the [GitHub App](https://circleci.com/docs/guides/orchestrate/github-trigger-event-options/), with access restricted to this repository where possible.

1. Set up one GitHub App pipeline. Both checkout and config must refer to the same repository and revision. Select `.circleci/config.yml`. Avoid automatic sample commits and duplicate OAuth pipelines.
2. Give it one **All pushes** trigger. Do not select any pull request, fork, schedule or cross-repository trigger. Disable fork builds and fork secrets wherever those switches exist. GitHub App pipelines exclude forked PRs at the source. Review other existing triggers before enabling.
3. The workflow also checks the integration, event, owner and repository and requires a branch with no tag. PR events, tags, API calls and schedules will not pass. A push to an in-repository branch still runs if a PR is open. A merge to main is a new trusted push, so review code before merging.
4. Keep check jobs free of project secrets, privileged contexts and write credentials. Check branch protection, code review, read-only checkout access and the default permissions of every connected app.
5. Verify a same-repo branch push runs one workflow and a PR event does not start a second one. Confirm no fork trigger exists. Keep the signing context confined to the signing job.

The active config runs the Android build, JVM tests, compiled APK checks, docs checks and semantic version tests. APKs under `dist/check` use temporary identities and cannot update a production install. The plan job produces a proposed version and notes or a skip reason. The preview tag `v0.7.0` is the version baseline. When the plan has no release, candidate assembly, signing and publication skip.

## Protected main

Push the change to a branch in this repository. Wait for both `ci/circleci: check` and `ci/circleci: version-check` from the CircleCI GitHub App. Advance main to the exact tested commit, with the current main already in its history. These checks apply to administrators too. GitHub blocks force pushes and deletion. The candidate and signing jobs run only after a push to main, so they are not pre-merge requirements.

## Android signing

The candidate job compiles the proposed version without secrets. It adds the commit ID to the APK and passes only the aligned APK and signing script to the signing job. The signing job does not check out the repository. It checks the script hash pinned in `.circleci/config.yml` and verifies the package, version, commit and production certificate. It exposes only the APK and its checksum in `dist/release`. Review the script and update its pinned SHA-256 together.

The public SHA-256 fingerprint of the production signing certificate is

```text
344fcb5d20aa227157c561a6da4f6c96bbdfdf80eb8f441016e9bd37f1a4962c
```

Use `apksigner verify --print-certs Drawer-Relay-VERSION.apk` from Android Build Tools and compare the signer certificate digest. Also check the release files with `sha256sum -c SHA256SUMS`. A checksum alone does not identify the signer.

Only the `drawer-relay-sign` context supplies the signing identity. It must require this exact CircleCI project, GitHub App push, checkout repository ID, event owner and repository, branch `main` and ref `refs/heads/main`. Deny SSH reruns and API-supplied configurations. Anyone who can change trusted main code or CircleCI policy can affect release security. Review those permissions before granting access. To stop signing, block access to the context with a deny-all expression and cancel outstanding signing jobs. Keep the original key for future updates.

## Conventional Commits

Keep each commit focused. When squash merging, choose a conventional title and include any breaking-change footer. [semantic-release](https://semantic-release.gitbook.io/semantic-release/) reads merged commit messages since the last reachable stable tag. The largest applicable version change wins.

| Example after v0.7.0 | Result |
| --- | --- |
| `fix: restore search focus after unlock` | 0.7.1 |
| `perf: reduce widget redraws` | 0.7.1 |
| `feat(lens): add an optional shortcut` | 0.8.0 |
| `feat!: change the saved profile format` or a `BREAKING CHANGE:` footer | 1.0.0 |
| Only `docs:`, `test:`, `ci:` or `chore:` changes without a breaking change | No release |

The Android build stamps a temporary source copy with the new version name, app footer and version code. The code is major × 1,000,000 + minor × 1,000 + patch, with minor and patch capped at 999. The checkout keeps its development version. No automated version commit or npm publication is needed.

## Automatic publication

CircleCI passes the signed APK and checksum through the workflow workspace. A clean Android job without a context verifies the package, commit, version, alignment, checksum and pinned signing certificate. It records the workflow ID, revision, tag and digest in a verification receipt. The serialized publication job recomputes the release plan from full history, checks that receipt against the exact APK, and checks the remote main tip before semantic-release creates the tag, notes and [release assets](https://github.com/Dr-Crow/drawer-relay/releases).

Only the publish job uses the separate `drawer-relay-publish` context. Apply the same project and event restrictions as the signing context. Set `DR_RELEASE_TOKEN` to a fine-grained GitHub token for this repository with Contents read and write and the default Metadata read permission. Keep workflow, administration, issue and pull request writes disabled. Rotate before expiration and verify a release with the replacement before revoking the old token. Contexts restrict when jobs run with secrets. A token itself has repository contents access beyond releases, so retain branch protection and review changes to CI scripts carefully.

The preview tag has no release APK. Never distribute test artifacts from `dist/check`. The example and active CircleCI configurations are kept identical by tests.

## Cutover and fallback

The same committed file, `ci/publisher`, selects exactly one publisher for a revision. With `circleci`, the restricted job runs `ci/publish.mjs` and requires the receipt from its own workflow. With `actions`, CircleCI still builds and signs, then halts its publication and confirmation jobs. Actions checks the four CircleCI statuses and downloads the signed files twice across separate jobs. Its dedicated `ci/publish-actions.mjs` entry point uses the temporary workflow token and verified tag and digest. It requires no CircleCI secret. Changing an Actions variable alone cannot switch publishers.

For a rollback, first stop outstanding publish jobs and inspect any existing tag as described below. For future releases, change the single line in `ci/publisher` to `actions` on a checked branch, run both publisher tests and promote the tested commit through branch protection. A routing-only commit does not bump the version. The last working hybrid implementation is available at `ed452132c5f1d24cc40bdc06f86f5472f418a615` for comparison. Never reset protected main.

**Cutover requires a real published release.** Keep the Actions workflow until the CircleCI `publish` job and its credential-free `confirm-release` job both ran for the intended SHA and emitted the release evidence. The latter must print `PASS public APK and SHA256SUMS match the verified files` with the planned tag, commit and digest. It checks the remote tag before and after downloading both public assets, compares their exact bytes against the verified workspace and checks the APK signer, package, version, commit and alignment. The Actions fallback runs the same check after its publish step. A green workflow, skipped job, test artifact or tag alone is insufficient. Record the exact signing and confirmation job IDs and evidence before retiring the fallback.

## Pause and recover

Block the publishing context and cancel pending releases to pause publication. Restrict the signing context separately to stop signing. Keep the signing backup and published tags. If publication fails, inspect both the release and its tag before retrying. If the tag exists, recover verified assets for that exact commit and check their signature before attaching them. Never move a published tag or substitute a test APK.

### Interrupted publication

When the tag exists, semantic-release can see no new commits. A main retry on that exact tag now stops for inspection. Get the full commit, tag and APK SHA-256 from the original verification output. Use a full checkout of the reviewed code, Android Build Tools 36.0.0, and GitHub CLI access to this repository including drafts. With other publishers stopped, start with read-only inspection.

```bash
python3 -I ci/recover_release.py "$TAG" "$COMMIT" "$APK_SHA256"
```

The helper requires an existing lightweight tag at that exact commit. It checks trusted CircleCI statuses for a single successful build and signing workflow, retrieves its original pair of artifacts and checks the production signature, commit, package, version, checksum and recorded digest. A complete public release must also pass the public download check. Exit 2 means verified files are available but recovery is needed. A missing or moved tag, conflicting assets, ambiguous release records, expired artifacts or a failed verification require investigation. Never rebuild a replacement for that tag.

After reviewing the read-only result and authorizing recovery, repeat that command with `--apply`. It uses `gh release create --draft --verify-tag` only if the release is absent, fills missing assets without overwriting, checks both stored files and the tag again, then publishes a verified draft and checks the public downloads. A partial public release gets only its missing assets. Do not use a recovery run as proof of automatic publication.

## Reproduce checks locally

With [Android build prerequisites](docs/DEVELOPMENT.md), Git, Node 24.10+ on the 24.x line and npm, run the following from the repository root.

```bash
npm ci --ignore-scripts --no-audit --no-fund
node --test tests/semver.test.mjs
node tests/core-dry-run.mjs
node tests/publishers.mjs
python3 tests/check_pipeline.py  # requires PyYAML
python3 tests/release_gate_test.py
python3 tests/verify_circle_test.py
python3 tests/rehearse_semantic.py
```

The rehearsal creates a temporary local Git history, analyzes a sample feature, generates notes and signs an APK with a disposable certificate. It verifies the compiled version, settings footer, checksum and signer without GitHub credentials. Both publisher paths use disposable Git mirrors to simulate failure after the tag push. Recovery uses a simulated GitHub API with the real test APK and a local Git tag. The simulated upload in `tests/publish.py` tests the older manual-tag CLI path only. These tests do not publish a release.
