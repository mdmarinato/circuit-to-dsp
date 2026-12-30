# Frozen separate inductive example corpus

[Roadmap](../roadmap.md) · [Direct inductor current audit](experimental-mna-rlc-audit-2026-12-30.md) · [Original source manifest](../../tests/fixtures/mna_rc_example_corpus.json) · [Inductive overlay](../../tests/fixtures/mna_rlc_example_corpus.json)

Base: `6e2014d09fa07eef63090dbc773be15beaea3e7e`.

The frozen 17-example source population remains the same as the
R/C audit. A separate byte-pinned eligibility overlay declares the
five fixed inductive examples (loaded RL, series RLC low/band/high
pass, parallel resonator). It binds the original source manifest
digest, every expected voltage/current probe, and terminal labels
of each oriented capacitor or inductor. The 12 exclusions consist
of four R/C-only examples and eight explicitly different model
kinds (six diode, one amplifier and one variable resistor). They
are exclusions, not failed or qualified measurements.

```bash
python -m scripts.check_mna_rlc_corpus
python -m unittest discover -s tests -p test_mna_rlc_corpus.py -v
```

A source manifest change, population drift, or eligibility mismatch
blocks the audit. Missing probes, incorrect current units, reversed
recorded branch orientation or an eligible audit blocker prevent a
passing aggregate. Four tests include the real 5-case numerical
audit and all those fail-closed checks. The original frozen R/C
manifest and command are not modified.

The actual command passed all 5 eligible examples and all 18 probes
(13 voltage and five direct native ngspice current probes). Current
errors are explicitly A/V, not V/V; maximum 5.29e-12 A/V. The
existing product export is independently checked in each case.
There is no widening of the product `--mna-audit` profile, release,
Studio dispatch, DAW or hardware claim.
