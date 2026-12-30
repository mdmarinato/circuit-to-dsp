# Varied ideal Sallen-Key qualification and constraint controls

[Roadmap](../roadmap.md) · [Exact ideal-feedback MNA](experimental-mna-ideal-feedback-2026-12-30.md) · [Native cross-audit](experimental-mna-native-corpus-2026-12-30.md)

Base: ade5f1f792a39324244cfcc904a9ceeee1271c96.

The nominal Sallen-Key impulse results were not enough to justify
widening a product profile. This separate offline audit freezes four
value strata and one passive-order/orientation permutation. It
requires the exact existing unity-gain negative-feedback topology,
the ordinary independently-checked CLI export, and an independent
MNA model with the explicit ideal amplifier constraint. The same
4096-sample dyadic step/seeded noise from the series RLC qualification
is compared against the analytic bilinear Sallen-Key response.
The existing ngspice gain-1e9 proxy is labelled separately from
the exact ideal constraint.

    python -m scripts.check_mna_sallen_key

The nominal and reversed cases have identical electrical values and
different passive card order and terminal direction. The other
fixed strata are asymmetric (4.7 kohm/22 kohm, 47 nF/10 nF),
low corner (47 kohm/47 kohm, 100 nF/22 nF), and high corner
(2.2 kohm/4.7 kohm, 4.7 nF/2.2 nF). The full audit requires
both native impulse and non-impulse limits, retaining 1e-10 V JS
equivalence and 1e-7 V native waveform limits.

| Case | Candidate JS vs analytic peak (V) | Candidate JS vs product (V) | Candidate native vs JS (V) | Product native vs JS (V) |
| --- | ---: | ---: | ---: | ---: |
| Reference | 2.79e-13 | 1.41e-11 | 1.85e-8 | 1.62e-7 |
| Asymmetric | 8.80e-13 | 3.63e-11 | 6.66e-8 | 1.04e-6 |
| Low corner | 3.28e-12 | 7.08e-9 | 2.21e-7 | 7.56e-5 |
| High corner | 1.17e-13 | 6.35e-14 | 1.79e-8 | 1.63e-8 |
| Reference reversed | 2.79e-13 | 1.41e-11 | 1.85e-8 | 1.62e-7 |

The full result is **incomplete** (1/5 passed both product and
candidate), and no gate was relaxed. The candidate's separate
non-impulse criteria pass in 4/5; the slow case fails JS equivalence
to the original product and native waveform. The ordinary product
remains unchanged; the source-accurate candidate is not licensed
to override a failed original-equivalence criterion.

Controls distinguish the actual boundaries. Positive feedback is
refused by exact topology recognition. The deliberately near-static
10 Mohm/10 Mohm case initially **passes the experimental pole
margin**, so it is not falsely recorded as an experimental guard;
the existing product comparison independently refuses its
measurable impulse tail after 65,536 frames and produces no export.
That is the intended fail-closed product boundary.

Five focused regressions cover scope separation, passive orientation,
the real high-corner result, both controls, and an injected native
non-impulse mismatch. The command exits nonzero when incomplete.

    python -m unittest discover -s tests -p test_mna_sallen_key.py -v

Neither existing CLI audit switch is widened; this identifies
a concrete numerical improvement target, not hardware, DAW,
recognition or release evidence. Next, examine numerically stable
slow-pole active state updates and distinguish emitted coefficient
rounding from arithmetic before any candidate publication option.
