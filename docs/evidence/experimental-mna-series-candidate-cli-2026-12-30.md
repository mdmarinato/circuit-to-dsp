# Explicit series RLC MNA candidate export

[Roadmap](../roadmap.md) · [Precision attribution](experimental-mna-second-order-precision-2026-12-30.md) · [Native audit](experimental-mna-native-corpus-2026-12-30.md)

Base: 5ca524accc599358e96bcfef5c0f2c48afcbc17d.

The separately qualified alternate state realization may now be
requested explicitly with --mna-kernel-rlc. The scope is precisely
the existing verified three-component series RLC text topology,
not the entire inductive corpus. This option is mutually exclusive
with the two ordinary MNA audit profiles, WDF, finite op-amp,
attenuator and staged modes. It does not modify default conversion,
Studio dispatch or the near-unit-pole safety checks.

    python circuit2vult/circuit2vult.py examples/series_rlc_high_pass.cir --mna-kernel-rlc --out build/rlc-native-candidate

First, the original realization and its existing product comparison
must succeed. The input graph is then independently rebuilt and the
oriented MNA capacitor/inductor state kernel is generated.
The compiled original and candidate JS waveforms must agree within
1e-10 V. The candidate then must separately pass the product's
existing comparison, followed by the complete JS and native float32
MNA probe cross-audit (including direct ngspice inductor current).
Only the exact candidate source that passed every check is written;
the standard graph/deck stays intact. The report preserves the original
measurement and source identity, candidate measurement and source
identity, waveform equivalence and native probe evidence.
A failure at any stage returns nonzero with no partial export.

Three focused tests include all three actual series RLC CLI exports
(low-, band-, high-pass), original-versus-candidate source identity,
native output/current probe receipts, scope refusal and original,
candidate and native gate failure controls. All three real candidate
exports passed while the ordinary CLI produced the unchanged original
source. The original and candidate remain distinct implementations;
there is no transparent fallback when a gate fails.

    python -m unittest discover -s tests -p test_mna_cli_candidate.py -v

This opt-in resolves the measured precision limitation for the
checked three-example candidate realization. It does not claim a
universal numerical bound, broader circuit support, physical
measurements, DAW or browser qualification, or change the default
product export.
