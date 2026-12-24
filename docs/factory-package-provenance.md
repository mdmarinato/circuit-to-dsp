# Factory source package provenance check

Later verification: [local receipt for c7fc5e0](factory-package-receipt-c7fc5e0.md).

## Local preview audit, not a release

On **2026-12-24 at 03:14 UTC**, two clean local packaging runs used
preview commit **77c3174bd32c9bdbccba073aa9e914fd065a3639**,
tree **1085cd9c133ba2417ba4d2c55d2392380a97aa52**, and Git **2.56.1**.
The preview carried the committed version field 0.10.0-rc.2. That field
determines the local file names; these bytes are **not** the published
RC2, a new candidate version, or a distribution artifact.

The two runs used different caller time zones, America/Los_Angeles and
Asia/Tokyo. All four outputs matched byte for byte. The independent
archive checker re-read **586 regular paths per archive**, checked mode
and bytes against Git, verified the standalone POC 00 and manifest, and
reproduced both archive bytes with fresh local Git commands. This is
same-commit, same-toolchain evidence; it does not promise byte equality
across Git/compressor versions or different commits with the same tree.

| Local audit file | SHA-256 |
| --- | --- |
| circuit2dsp-0.10.0-rc.2.tar.gz | a1c60faf842cf914117014f7fa288cf40992e054558fadefef1530d3fe011635 |
| circuit2dsp-0.10.0-rc.2.zip | bd9cb586aca5960dd4da6931e9d4b93a5ed600b4659521ed0b82358b257c0925 |
| poc-00.html | a5af4fb6ee69978a5d346f5aaecde8f17bdd995e02eb5bd569f14ba05446054a |
| SHA256SUMS.txt | 1056a6aacc548e072eab850037678aabd099986a7fff5bc7645cdd4d5436880f |

The checker JSON report, including these hashes and tree identity, had
SHA-256 35e03dea852eefce20fb798862484f695a6167a64ae18a4793de3b46fe8a0bf7.
As a negative control, one README byte inside a disposable ZIP copy was
changed without changing its length. Recomputed package checksums passed
a basic checksum check, but source verification rejected the archived
README as different from Git. A checksum list alone is not provenance.

## Reproduce without a tag or deployment

From a repository that already contains the exact preview commit:

```sh
set -eu
scratch=$(mktemp -d)
git worktree add --detach "$scratch/source" 77c3174bd32c9bdbccba073aa9e914fd065a3639
(
  cd "$scratch/source"
  test "$(git rev-parse HEAD^{tree})" = 1085cd9c133ba2417ba4d2c55d2392380a97aa52
  test -z "$(git status --porcelain)"
  tag=v$(node -p 'require("./package.json").version')
  TZ=America/Los_Angeles bash scripts/package_release.sh "$tag" "$scratch/a"
  TZ=Asia/Tokyo bash scripts/package_release.sh "$tag" "$scratch/b"
  for file in "$scratch"/a/*; do cmp "$file" "$scratch/b/${file##*/}"; done
  python scripts/check_release_archive.py "$scratch/a" --source . --reproduce
  python scripts/check_release_archive.py "$scratch/b" --source . --reproduce
)
```

The tag-shaped argument is a version check only: the packaging script
does not create a tag. Audit bundles stay local. Neither checkout nor
packaging runs the server or a DAW.

## Keep a local checkpoint between stages

Use one private evidence directory per attempt, outside the checkout. Keep
the exact commit and tree, UTC time, and pre/post worktree status (including
untracked files). Record them at the actual stage boundaries; a clean
checkout recovered later does not supply missing evidence for an earlier run.
Use a trusted Git environment, with repository-selection overrides unset.

Preserve the original files, not only their checksums:

| Stage | Keep | What it establishes |
| --- | --- | --- |
| Verification | Unmodified `make verify` log; SHA-256; recorded exit status and a separate `DONE` marker written only after exit 0 | The recorded invocation completed successfully, if source identity also matches |
| Factory checks | Entire output directory, including `qualification.json` and the named logs | The exact scope, status, and checks in the receipt; `software_only` stays software-only |
| Package (if built) | Both source archives, standalone files, `SHA256SUMS.txt`, and the archive checker's JSON report | Verification of those local bytes if the report confirms the same commit/tree; not authorization to publish |

Also keep a SHA-256 manifest of the checkpoint files, excluding the new
manifest itself. Save snapshots to approved private storage that survives
machine recreation; don't publish them, and review logs for sensitive data
before transfer. Do not invent a completion marker from a log line such as
`OK`, because that can belong to just one subprocess. Missing files, unknown
exit status, in-progress stages, or mismatched identity mean **partial**:
list the missing evidence and do not promote the attempt to qualified. A
complete checkpoint preserves the underlying gates; it does not replace
them or imply hardware, DAW, or distribution qualification.

## Opt-in POC 01 local preview

For private file-browser testing from a trusted checkout, emit a neutral
single-file preview and its provenance into a new directory:

```sh
python scripts/package_poc01_local.py /path/to/new-local-directory
```

Open **poc-01-local-preview.html** directly. The runtime JS and CSS are
embedded intact from the exact committed Git blobs (including the shared
model code). The preview needs no server or additional file requests.
The Barton and model attribution links remain explicit external links;
they are not loaded unless followed. No external drawing, recording or
other media is included. The optional local WAV input is opt-in and only
the user's selection is read in the browser. The HTML uses a hash-based
content policy to restrict resource loading; its provenance JSON records
the commit, tree and all relevant input and output hashes.

For a tested Chromium or Firefox executable, run the silent offline smoke:

```sh
node scripts/check_poc01_local_package.cjs /path/to/poc-01-local-preview.html chromium /path/to/chromium
```

The smoke exercises controls in a narrow viewport without loading audio
or opening an audio context. The packaging command does not affect the
normal release workflow or release assets. The local filename is version
neutral; it is not the separately published RC2 or a new released version.

## Remaining distribution gates

Before an authorized candidate is distributed, choose an unused version
and qualify the exact versioned commit again. Check that its release
notes, assets and narrow support claims agree with that commit. POC 01
HTML, CSS and JS are in the source archives; the current hooks only emit
POC 00 as a separate standalone HTML asset. The opt-in local POC 01 does
not establish public standalone delivery, third-party reuse rights, native bundles,
a completed [DAW session](factory-daw-acceptance.md), or physical-circuit
equivalence. It creates no public, signed or notarized artifact and changes
nothing on the VPS.

### Check a recovered Factory receipt without rerunning tests

Requires a POSIX system with no-follow file support (Linux or macOS).

```sh
python scripts/verify_factory_receipt.py /private/checkpoint/factory \
  --commit FULL_COMMIT_ID --tree FULL_TREE_ID --browser none
```

Supply both object IDs and the expected browser scope from your trusted
checkpoint, not from the receipt being checked. Choose `none`,
`chromium`, `firefox`, or `both` to match the intended run. The verifier
checks a complete successful v1 receipt against this checkout's Factory
check plan and compares its listed SHA-256 values to the retained files.
It does not run those checks again. Software-only stays
`software_only`; asking for a browser scope does not promote it.
Firefox uses the existing plan, which skips the two transport-sensitive
checks. Use the verifier from the corresponding check plan if it changes.

This is a consistency and integrity check, not an authenticity check:
someone who can rewrite all evidence can also rewrite its hashes. It
does not prove that tests ran, supply missing evidence, certify a
package, or authorize a release.

### Diagnose a single front before running the full gate

From the checkout with the usual review dependencies available:

| Command | Diagnostic scope |
| --- | --- |
| `python scripts/check_focus.py kicad` | Native import, passive boundaries, values and ports, and HTTP projection controls |
| `python scripts/check_focus.py numeric` | Periodic/edge ADAA and diode numerical regressions, without Studio or playback |
| `python scripts/check_focus.py docs` | CI's local Markdown link and anchor checker on Git-tracked files; no external URL checks |

The summary is always `focused_only`. An empty or unknown selection, test
failure, or skip is not a pass. Use the full verification and release
gates separately; a green result here does not replace them.

See the [preview evidence index](evidence/preview-wave-test-index.md) for
the recorded test scope, reproducible checks, and open gates for the next wave.

### Check a recovered development environment

Run `python scripts/check_dev_environment.py` with the review Python
interpreter on the recovered checkout. The report inventories local CLI and
Python prerequisites, runs the checkout's Vult version command, loads the
existing ngspice library without setup, resolves Playwright, and opens and
closes an ephemeral IPv4 loopback socket. On Linux it also probes a Unix
stream socket in a private temporary directory; on other systems the Unix
probe is not applicable. It does not download, install,
write to the source tree, or launch a browser.

`blocked` in the Chromium row means a local prerequisite is missing.
`launch_not_tested` means only the executable, Playwright resolution and
the applicable local socket probes passed. Neither certifies browser
startup, its control transport, or the product. Use `check_focus.py` for
a focused software run while browser capability remains unresolved,
without substituting it for a browser or release gate. Process exit 0
means the inventory was printed, not that all prerequisites are present.
