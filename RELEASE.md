# CircleCI and semantic-release

[Project overview](README.md) · [Build locally](docs/DEVELOPMENT.md) · [Device checks](docs/ACCEPTANCE.md)

## Push-only project

Use the existing **Dr-Crow** CircleCI organization. Check the org identity before adding a project. The target is the public GitHub repository **Dr-Crow/drawer-relay**. Use the [GitHub App](https://circleci.com/docs/guides/orchestrate/github-trigger-event-options/), with access restricted to this repository where possible.

1. Set up one GitHub App pipeline. Both checkout and config must refer to the same repository and revision. Select `.circleci/config.yml`. Avoid automatic sample commits and duplicate OAuth pipelines.
2. Give it one **All pushes** trigger. Do not select any pull request, fork, schedule or cross-repository trigger. Disable fork builds and fork secrets wherever those switches exist. GitHub App pipelines exclude forked PRs at the source. Review other existing triggers before enabling.
3. The workflow also checks the integration, event, owner and repository and requires a branch with no tag. PR events, tags, API calls and schedules will not pass. A push to an in-repository branch still runs if a PR is open. A merge to main is a new trusted push, so review code before merging.
4. Keep check jobs free of project secrets, privileged contexts and write credentials. Check branch protection, code review, read-only checkout access and the default permissions of every connected app.
5. Verify a same-repo branch push runs one workflow and a PR event does not start a second one. Confirm no fork trigger exists. Keep the signing context confined to the signing job.

The active config runs the Android build, JVM tests, compiled APK checks, docs checks and semantic version tests. APKs under `dist/check` use temporary identities and cannot update a production install. The plan job produces a proposed version and notes or a skip reason. Until a baseline tag exists, both candidate assembly and signing skip. Publishing remains off.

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

## Before enabling releases

The file `.circleci/config.yml.example` is a historical publishing example and does not include the isolated signing job. Do not copy it over the active config.

- Choose a distribution license and review Google branding, the package ID, accessibility disclosure and the [fixed bar](Pixel-bottom-bar.md). Public source visibility by itself grants no open-source license.
- Establish the reviewed 0.7.0 preview as the baseline with a single `v0.7.0` Git tag. This tag need not have a public APK. Without a baseline the plan deliberately skips release. Protect main, release tags, CI files and release scripts. Require review before code reaches main.
- Create a durable release keystore outside Git and back it up securely. A production key cannot update the test-signed app in place. Restore the original Home provider before uninstalling any test version.
- Restrict each CircleCI context outside the repository to this project, trusted maintainers and protected main pushes. Deny PR, fork, SSH rerun and arbitrary trigger access. Context names in YAML provide no protection on their own. Never add secrets to ordinary project environment variables or source.
- **drawer-relay-sign** needs `DR_REPO` set to `Dr-Crow/drawer-relay`, `DR_PUBLIC_CERT_SHA256` as lowercase hex, `DR_P12_BASE64` and `DR_P12_PASSWORD` for one PKCS12 signing key. The signing job checks the project, branch, planned commit, version and certificate.
- **drawer-relay-publish** needs the same `DR_REPO` and a repository-scoped `GH_TOKEN` for Git contents and releases. No signing key belongs here. Issue and PR comments are disabled. Review GitHub rules for tag and Git notes pushes.
- Validate the template in CircleCI, including full history and tag checkout. Review the lockfile and restricted contexts. Rehearse on an approved test destination before activating. The publisher rechecks main, version, commit and checksum before semantic-release tags and uploads the signed APK and SHA256SUMS. If tagging succeeds but upload fails, inspect that tag and release before retrying. Never move a published tag.

## Reproduce checks locally

With [Android build prerequisites](docs/DEVELOPMENT.md), Git, Node 24.10+ on the 24.x line and npm, run the following from the repository root.

```bash
npm ci --ignore-scripts --no-audit --no-fund
node --test tests/semver.test.mjs
node tests/core-dry-run.mjs
python3 tests/rehearse_semantic.py
```

The rehearsal creates a temporary local Git history, analyzes a sample feature, generates notes and signs an APK with a disposable certificate. It verifies the compiled version, settings footer, checksum and signer without GitHub credentials. The simulated upload in `tests/publish.py` tests the older manual-tag CLI path only. Live GitHub publication and hosted CircleCI execution require separate verification.
