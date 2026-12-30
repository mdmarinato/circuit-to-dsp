# Signed Sallen-Key bundle integrity and optional local remeasurement

[Build guide](../build.md) · [Signed CLI correction](sallen-signed-cli-2026-12-30.md) · [Roadmap](../roadmap.md)

Base: 87bb7a44e6733f0975b7afdf4cb28f83f08722dc.

The word **signed** in this profile refers to the sign of the pole
trace, not a cryptographic signature. A correction bundle includes
a normalized circuit, source and report.json. A local verifier
checks the original input and the whole receipt rather than relying
on its passed label.

    python -m scripts.verify_sallen_signed_receipt build/sallen-precision --input examples/sallen_key.cir

Run from the matching code checkout. The verifier requires POSIX
no-follow/nonblocking file reads, anchors the bundle members in an
opened real directory, requires exactly the three expected files,
limits file sizes, parses JSON without duplicate keys or nonfinite
constants, and rejects a symlink or nonregular member. It
independently reads the bounded original literal graph and checks
the source/netlist bytes against the deterministic ordinary and
signed graph-derived sources. It checks both original/candidate AC
receipts and identities, the recorded stimulus and limits, numeric
metrics and tail bounds, and the generated native wrapper/source
identity consistency. An explicit not_verified authenticity
field remains in the result. Recorded aggregate values are not
the native trace itself; the integrity check cannot establish
that an untrusted author actually ran the claimed measurements.

To rerun the software tests rather than only check consistency:

    python -m scripts.verify_sallen_signed_receipt build/sallen-precision --input examples/sallen_key.cir --remeasure

This optional run executes only freshly derived source for the
validated graph, not bundle-provided executable code. It remeasures
the ordinary product and the independent 48 kHz correction
against their existing AC, decimal, float32 long waveform,
impulse/tail and process/reset limits. It does not rewrite the
bundle and still cannot establish hardware behavior, a DAW run,
prior measurement authenticity, or production deployment.

    python -m unittest discover -s tests -p test_verify_sallen_signed_receipt.py -v

Nine tests create a real checked export, verify without
remeasurement, rerun the optional measurement, refuse wrong input,
tampered source/netlist, out-of-limit metrics, mismatched
stimulus/native/nested receipt identities, duplicated JSON keys,
nonfinite numbers, altered AC point grids or aggregates, and unexpected/symlink members. The full existing
CLI replay verified all 24 published bundles and preserved the
four documented fail-closed cases (28/28 expected outcomes).

No source selection, existing gate, default export, recognized
graph scope, sampling rate, Studio profile or hardware claim changes.


## Follow-up: reconcile the AC point population

Base: 92e217e121fcafd39b55d9caf43a33de260f2f74. The integrity
verifier initially checked aggregate AC bounds but did not
recompute those aggregates from the receipt's 64 point records.
Require the exact ordered 20 Hz–20 kHz logarithmic grid and its
48 kHz bilinear-mapped analog frequencies, finite signed gain and
phase errors, unchanged per-point maximum limits, and agreement
of reported maximum/RMS values with the recorded point data.

An injected frequency, out-of-limit point, or in-limit point
that no longer matches the summary is rejected even when the
matching nested and top-level AC records are changed together.
This is consistency of the receipt, not regeneration of complex
waveforms or authentication. The optional local remeasurement
remains the independent check. Nine verifier regressions pass.
A focused real CLI replay of reference, reversed low corner,
above-Nyquist and fast overdamped cases verifies all four
published bundle point grids and aggregates; the known boundary
high-Q failure still refuses. This is five expected outcomes,
not a new general topology qualification.
