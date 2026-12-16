## What changed?

Use a Conventional Commit title for the squash commit. Describe any breaking change in the footer.

## Verification

- [ ] Ran `python3 tests/check_docs.py` and `bash ci/build.sh check`.
- [ ] Ran `node --test tests/semver.test.mjs` for release changes.
- [ ] Listed device checks performed and what remains unverified.
- [ ] Checked accessibility, privacy and rollback implications.
- [ ] Excluded APKs, keys, secrets and personal screenshots.

Forked pull requests do not trigger the project's CircleCI pipeline.
