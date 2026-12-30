# Two-word internal active-state candidate (scalar output)

The [preregistered experiment](mna-active-two-word-preregister-2026-12-30.md)
used the unchanged six cases, normalized coefficient pairs, existing
ordered-pair generator, scalar output and every original gate. All
52 JS probes and all independent reference/JS conservation gates pass.
The same 44 native probes pass; no prior individual pass regressed,
but none of the three representable refusals recovered. Native
conservation improves from 3/6 to 5/6, while full qualification
remains 2/6. The preregistered success criterion was **not met**.

| Fixture/probe | Previous native maximum | Pair native maximum | Gate |
| --- | ---: | ---: | --- |
| Follower raw | 1.223e-5 V | 1.085e-5 V | refused |
| Follower Eraw | 1.591e-8 A/V | 2.069e-8 A/V | refused |
| Inverter raw | 6.101e-6 V | 8.042e-6 V | refused |
| Inverter Eraw | 7.071e-9 A/V | 1.452e-8 A/V | refused |
| Follower holdout raw | 2.159e-6 V | 2.159e-6 V | refused |
| Follower holdout Eraw | 2.560e-9 A/V | 2.482e-9 A/V | refused |
| Inverter holdout raw | 1.089e-5 V | 9.616e-6 V | refused |
| Inverter holdout Eraw | 2.179e-8 A/V | 7.322e-9 A/V | refused |

The five irreducible scalar-output floor failures persist. A generated
C++ source inspection identified a further numerical hypothesis:
Vult 0.4.15 reorganizes the multi-term error expression into a flat
addition sequence, including the two-sum error and product residual.
This is not the ordered floating-point arithmetic intended by the
pair source. It is evidence of an expression-order discrepancy,
not yet proof that it causes the measured waveform errors. A subsequent
separate candidate will explicitly preserve binary operation boundaries
and check emitted source and measured results. No change to the
existing Sallen source, native host, converter or product default.

    python -m scripts.check_mna_active_two_word
    python -m unittest discover -s tests -p test_mna_active_two_word.py -v

Four focused tests passed; the study intentionally exits nonzero
because native qualification is incomplete.
