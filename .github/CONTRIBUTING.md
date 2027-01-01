# Contributing to Circuit2DSP

[Developer setup](../docs/build.md) · [CI checks](workflows/check.yml) · [Security reports](SECURITY.md) · [License](../LICENSE)

For documentation changes, stage new files and run `python3 .github/check-references.py` and `git diff --cached --check` from the repository root.

Report a [bug or feature request](https://github.com/mdmarinato/circuit-to-dsp/issues/new) with the Studio version, input type and expected result. Follow the [security policy](SECURITY.md) for sensitive issues.

Write user-facing text, documentation, code comments, new filenames, commit messages, pull requests and release notes in English. Preserve source identifiers and third-party attribution.

## Start a development branch

Use a clean checkout. Keep any work in progress on its own branch. Replace `feature/my-change` with a short name for the change.

```sh
git status --short
git fetch origin main
git switch --no-track -c feature/my-change origin/main
```

Follow the developer setup linked above. Use the repository's `.editorconfig` and keep formatting changes limited to the files you edit. Before opening a pull request, run the relevant tests and check the staged changes with `git diff --cached --check`.

## Set up and verify

Follow the [build guide](../docs/build.md) and run the checks that exercise your change.

## Prepare a change

- Include a reproducible input, expected behavior and regression test. For scans, add an ambiguous or disconnected control and check that unsafe drafts remain blocked.
- Separate extraction accuracy, simulation, compiled Vult comparisons and measured hardware evidence. Mark missing comparisons as unverified. Document the stimulus, probe, sample rate, tolerances and reference for numerical claims.
- For interface changes, test keyboard navigation, narrow screens and the exported files. Keep private uploads and generated reports out of Git.
- Describe the tested cases and remaining limits in the pull request. Update the [roadmap](../docs/roadmap.md#circuit2dsp-conversion-and-validation-roadmap) when coverage changes.

## Publish a release

Use a verified commit on `main`. Record the changes and test limits in the [changelog](../CHANGELOG.md). Update both npm manifests, the version and release link in Studio, the root download links and the installation guide. Write the download links, changes, test results and remaining limits in `downloads/vX.Y.Z/README.md`. Check redistribution rights for fixtures and preserve third-party credits. Link the tagged source, component licenses and security guide in the notes. Refresh the README capture from the local service using a bundled circuit. Label any features that are ahead of the download.

Run `bash scripts/package_release.sh vVERSION release` from a clean checkout to test packaging in a new directory. Push the matching tag to run the [release workflow](../.github/workflows/release.yml). It runs the checks, builds ZIP and tar.gz archives and packages the standalone player. Download all four assets, verify the three hashes and save the published `SHA256SUMS.txt` alongside the versioned notes. [Hosting](../docs/deployment.md) is a separate step.

If the publisher fails after a tag is pushed, inspect the failure and the public release state first. Leave the tag in place. After the publishing fix passes review and CI on main, the authorized maintainer can retry **Publish release** from main with the exact 40-character tagged commit in `revision`. The workflow reruns the three checks on that commit and requires the current version tag to match it on main’s first-parent history. Only the preflight guard comes from the updated checkout. The archives, player and notes come from the tagged commit. A conflicting publication still stops the workflow.

Use `vX.Y.Z-rc.N` for public testing. The workflow marks candidates as pre-releases and keeps the current stable release as Latest. Publish a stable `vX.Y.Z` only after approval.

Keep only the current stable release public after verification. Move earlier releases and superseded candidates to drafts. Preserve the tags, assets and changelog. Link historical entries to their source tags.
