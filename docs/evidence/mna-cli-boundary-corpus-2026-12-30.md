# MNA bounded input preflight and complete CLI population replay

[Roadmap](../roadmap.md) · [MNA bundle verifier](mna-bundle-verifier-2026-12-30.md)

Base: cb4d702dc76bdd8ab90f9ec0b3eb35468400dabf.

The explicitly requested RC, RLC and series RLC candidate audits
only support bounded plain text. Previously the input could be
read without a limit, and PDF, raster or schematic recognition
could run before the option rejected the input kind. Reject those
known nontext suffixes before recognition, read at most 65,537
bytes and refuse more than 64 KiB, and reject the separate KiCad
SPICE grammar before the plain-text graph reader. The explicitly
requested Sallen-Key precision options share the bounded text
preflight. Ordinary recognition/CLI behavior is unchanged.

    python -m scripts.check_mna_cli_bundle_corpus

Replay the frozen 17 byte-pinned repository examples through all
three explicit MNA CLI options (51 selections). Reuse the exact
RC and RLC manifests and the exact three named series candidate
examples. Expected 12 published: 4 RC, 5 RLC, 3 series candidate;
39 out-of-scope refusals. For every published result, run the
explicit artifact verifier and check complete declared probes.
For a refusal, require the original known scope diagnostic and
no created destination. An unrelated tool or comparison failure
cannot count as a passing refusal.

    python -m unittest discover -s tests -p test_mna_cli_input_boundary.py -v

Five focused tests preserve the denominator, distinguish scope
from tool failures, check every opted-in option's early format
and size refusal (including the separate KiCad grammar), reject
unbounded input reads and preserve default recognition. No
new graph recognition, hardware, DAW or browser scope is claimed.

The exact detached checkpoint 5353665 (tree 9fc107554fa984809f49436f13bc391edc5730e5, later remote c6ebd33) reproduced all 51 selections: 12 verified publications and 39 correct refusals. Five boundary tests passed. An earlier working-copy run exposed an overly narrow diagnostic classifier and was not counted as qualification.
