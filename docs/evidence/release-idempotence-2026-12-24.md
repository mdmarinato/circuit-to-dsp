# Duplicate release guard

The [RC.3 tag-triggered run](https://github.com/mdmarinato/circuit-to-dsp/actions/runs/51616740915)
passed repository and plugin checks, then attempted to create a release
that was already published. Its duplicate error did not replace the
public files.

The local change introduces a read-only preflight. Verify the remote
tag's exact commit, publication kind (stable or prerelease), non-draft
status, and the four expected asset names, byte counts, and SHA-256
digests. An exact public match is a no-op. If the release is absent,
allow one create attempt; if it fails, re-read and accept only an exact
public match from a concurrent publisher. Conflicts, incomplete
metadata, and inaccessible state fail without changing an existing
release. Notes are not overwritten as part of an idempotent rerun.

Run `PYTHONPATH=.:tests python -m unittest test_release_preflight test_release`
from the checkout. Tests cover HTTP status classification and execute the
publisher's shell step with stub GitHub commands, including the
concurrent-publisher control. The saved official RC.3 metadata also
matches the four verified package files in a read-only replay. No
production workflow, tag, release or deployment was modified by this
local proof.
