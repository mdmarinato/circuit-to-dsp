# MNA bundle integrity, cross-receipt checks and optional remeasurement

[Build guide](../build.md) · [Roadmap](../roadmap.md) · [Complex-frequency witnesses](mna-frequency-witness-2026-12-30.md)

Base: 2a421ded93f6e01218b0437f43c3593e10481afe.

The R/C and R/L/C audit and series RLC candidate now have an
explicit local receipt verifier. It requires the original bounded
plain-text input and the requested profile, rather than accepting
a status label or silently inferring the selected export.

    python -m scripts.verify_mna_receipt build/rc-audited --input examples/bridge_rc.cir --profile rc
    python -m scripts.verify_mna_receipt build/rlc-audited --input examples/series_rlc_high_pass.cir --profile rlc
    python -m scripts.verify_mna_receipt build/rlc-native-candidate --input examples/series_rlc_high_pass.cir --profile rlc-kernel --remeasure

It rejects unexpected bundle artifacts and symlinks with bounded
POSIX no-follow reads, strict JSON and deterministic reconstruction
of the original graph, normalized netlist and requested source.
Reconcile the ordinary 64-point AC report, exact MNA probe
population, source hashes, complex frequency witnesses, oriented
voltage/current units and unchanged limits. For the series RLC
candidate also reconstruct the LC scale and check the original and
candidate source/JS identities, the impulse/nonimpulse limits,
stimulus hash, and shared native target identity. All of these
checks also reconcile the exact pending JSON representation
before opt-in publication, including original NumPy scalar AC
point data; a cross-receipt mismatch fails closed.

Legacy receipts without the complex-point, [waveform witness](mna-waveform-witness-2026-12-30.md) and [conservation](mna-conservation-2026-12-30.md) schemas are not
silently accepted: regenerate the explicitly requested profile
to obtain point witnesses. The static verifier checks consistency
of recorded evidence, not authentication or original execution.
Time-domain peak summaries alone cannot independently prove
sample-level history. Optional remeasurement runs original and
candidate software gates with locally re-derived graph sources,
never arbitrary artifact code, and does not alter the package.

    python -m unittest discover -s tests -p test_verify_mna_receipt.py -v

The regression builds actual RC, RLC and RLC-kernel bundles;
checks explicit profile and optional remeasurement; refuses
mutated points, units, probe population, orientation, grid,
source/netlist/input, native identities, scale and limits, and
legacy missing schema. An injected nonimpulse native identity
mismatch also blocks real candidate publication without a
destination. No change to thresholds, default conversion,
recognized topology or sampling rate; no hardware, DAW, browser,
or cryptographic authenticity claim.
