# Compensated ideal-feedback delta-state precision

[Roadmap](../roadmap.md) · [Varied ideal-feedback study](experimental-mna-sallen-key-qualification-2026-12-30.md) · [Prior direct-form precision attribution](experimental-mna-second-order-precision-2026-12-30.md)

Base: 745544029b13aa9e978699ac1d5af8e1b89d0d83.

The low-corner ideal Sallen-Key case missed both the native
non-impulse waveform and the original product JS equivalence limits.
Retain the same five frozen input/order pairs, 48 kHz, 4096-sample
dyadic step/seeded noise, and 1e-7 V native and 1e-10 V JS limits.
Investigate a separate compensated kernel rather than replacing
the existing product or relaxing acceptance.

Write the exact state update as a delta, using `A-I`, then compensate
each state addition by the previous addition's rounding residual
(Kahan-style). The original matrix and the exact interval enclosure
of the effective rounded delta matrix must both meet the existing
Jury guard. The guard is not a general guarantee for compensation
arithmetic under arbitrary native duration, stimuli or FMA settings.

    python -m scripts.check_mna_sallen_compensated

Each case independently verifies the ordinary product's graph and
input hash, the candidate's existing full product comparison,
compiled JS versus the analytic bilinear result, and actual standalone
C++17 float32 with FMA contraction off. Check five separate probes
(node a, b, out; oriented capacitor c1, c2), including the reversed
passive terminals. Native output impulse checks retain the original
voltage/relative tolerances and the finite-gain ngspice E1e9 proxy;
that proxy is not an exact ideal-amplifier model. The independent
analytic calculation uses the exact ideal model.

| Case | Standard native vs JS (V) | Compensated native vs JS (V) | Max compensated native vs JS across five probes (V) | Compensated JS vs ordinary product (V) |
| --- | ---: | ---: | ---: | ---: |
| Reference | 1.844e-8 | 1.490e-8 | 1.492e-8 | 1.380e-11 |
| Asymmetric | 6.651e-8 | 1.490e-8 | 1.763e-8 | 3.533e-11 |
| Low corner | 2.206e-7 | 9.284e-9 | 1.587e-8 | 7.075e-9 |
| High corner | 1.781e-8 | 1.631e-8 | 1.996e-8 | 6.342e-14 |
| Reference reversed | 1.844e-8 | 1.490e-8 | 1.492e-8 | 1.380e-11 |

The independent candidate passes 5/5 cases and all 25 non-impulse
probes. Low-corner native output drift falls by about 24 times.
Original-product equivalence is still **4/5**: the command reports
**incomplete** (exit 1). The existing product, its guards, and
both CLI experimental gates remain unchanged.

## Remaining equivalence failure: emitted decimal coefficients

Extract the actual generated ordinary direct-form C++ literals and
operation order; emulate them as double precision before native
float32 conversion. Recognize both emitted next-state addition
orders (the high corner places feedback before input); reject
unrecognized arithmetic rather than assume it. The emulation
reproduces the ordinary compiled JS waveform exactly for all five
inputs. At the low corner the emitted decimal waveform differs
from the analytic reference by 7.07479e-9 V, while the compensated
JS differs from the same reference by 2.46594e-13 V. This isolates
the ordinary emitted decimal coefficients as the measurable
remaining JS fidelity issue for this fixture, not a justification
for bypassing the existing 1e-10 equivalence gate.

    python -m unittest discover -s tests -p test_mna_sallen_compensated.py -v

Four focused tests check the effective transition guard, the decimal
versus binary literal distinction, the slow-corner improvement with
its still-failed equivalence, and permutation/order handling.
No active profile is added. Next, investigate whether preserving
decimal precision/conditioning in the ordinary product can resolve
the discrepancy with unchanged gates, using independent controls
and default compatibility tests. This evidence does not qualify
hardware, DAW, browser, arbitrary topology, or an export release.
