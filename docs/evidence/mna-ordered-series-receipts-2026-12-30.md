# Ordered series RLC research receipt verifier

The frozen and prospective ordered series RLC studies have an
explicit profile verifier. Reconstruct every authored input and
original independent-storage guard, all three mixed-unit probe
identities and orientations, LC balance, both generated source
hashes, exact independent series-reference waveform hashes and
witness samples, native compiler metadata, physical-unit waveform
limits, scalar floor, terminal values and overlapping witness
samples. It re-derives each case and summary, including the
prospective incomplete status and original weak-damping refusal.

The current receipts contain compact maximum absolute-error
witnesses, rather than whole JS traces. For the measured
population the absolute reference maxima are below the existing
absolute per-unit limit, sufficient for the pointwise
absolute/relative gate. If a report would require the relative
allowance to establish a pass and the compact witness is
insufficient, reject it. This is conservative verification, not
a change to the study gates or a claim of authenticity.

    python -m scripts.check_mna_ordered_series > frozen.json
    python -m scripts.verify_mna_ordered_series_receipt frozen.json --profile frozen --remeasure
    python -m scripts.check_mna_ordered_series_holdout > prospective.json
    python -m scripts.verify_mna_ordered_series_receipt prospective.json --profile prospective --remeasure

The prospective measurement exits nonzero because its candidate
status remains incomplete. Static verification reconciles both
reports: 45/45 ordered native observations in the frozen sample,
24/30 in the prospective sample, and the original guard per
population. Optional full remeasurement compares the regenerated
reports using the same toolchain. Two focused tests check actual
mixed-unit evidence, population/guard controls, source/reference/
floor/terminal and qualification mutations. The product CLI and
its receipts remain unchanged.

    python -m unittest discover -s tests -p test_mna_ordered_series_receipt.py -v
