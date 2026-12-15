# Contributing to Circuit2DSP

Start a focused branch from the latest `main`. Write user-facing text, documentation, code comments, new filenames, commit messages, pull requests and release notes in English. Preserve source identifiers and third-party attribution.

## Set up and verify

Follow the [local setup](README.md#run-locally). For full verification install Make, Tesseract with English data, Chromium and the ngspice shared library (`libngspice0` on Debian). Activate the virtual environment, then run these commands from the repository root.

```sh
python -m pip install -r requirements-review.txt
npm ci
make verify
```

Set `CHROMIUM_PATH` if Chromium is outside `/usr/bin/chromium`. Run `CIRCUIT_PREFIX=1 python scripts/check_studio.py` to check the Freeforge subpath. The [project record](docs/project.md#verify-and-rebuild) explains the reports in `build/`.

## Prepare a change

- Include a reproducible input, expected behavior and regression test. For scans, add an ambiguous or disconnected control and check that unsafe drafts remain blocked.
- Separate extraction accuracy, simulation, compiled Vult comparisons and measured hardware evidence. Mark missing comparisons as unverified. Document the stimulus, probe, sample rate, tolerances and reference for numerical claims.
- For interface changes, test keyboard navigation, narrow screens and the exported files. Keep private uploads and generated reports out of Git.
- Stage new files and run `python .github/check-references.py` and `git diff --cached --check`. Describe the tested cases and remaining limits in the pull request. Update the [roadmap](docs/roadmap.md) when coverage changes.

## Publish a release

Release from a verified commit on `main`. Update both npm manifests, the Studio title and release link, the README and [release notes](RELEASE.md) together. Credit mdmarinato and retain third-party notices. Review the changes since the previous tag and confirm redistribution rights for new fixtures. Pushing a matching `vX.Y.Z` tag triggers the [release workflow](.github/workflows/release.yml). It runs the checks and publishes a source archive, standalone player and checksums. Verify the downloaded files with `sha256sum -c SHA256SUMS.txt`. Hosting has a [separate deployment procedure](docs/project.md#deploy-under-the-freeforge-domain).
