# Asymmetric diode RC: recovery falsification

This is a negative qualification result for a numeric-only stimulus, not a
nonlinear WDF, physical diode/drive model, or audio comparison. The product
path is the same Vult generator used for an explicitly declared diode network.
The independent oracle uses literal ngspice diode model cards and an external
47 nF shunt capacitor. Tests used exact preview
`b24372f2d5f6c00ddc085ffdfcd0274e66475fb3` and locked Vult 0.4.15.

Run `python -m scripts.check_asymmetric_clip_recovery` with the locked Node
dependencies and libngspice installed. The command emits numeric JSON and
exits 1 on a mismatch. The [recorded result](evidence/asymmetric-diode-recovery-b24372f.json)
includes the predeclared limits, native literal deck template digest, all
four runs and controls. Pulses were ±0.8 V for 0.5 or 3 ms after a zero
prelude; each was followed by 8 ms of zero. The primary trace holds input
with 1 ns edges ending on the exact sample knots. There is no delay
alignment. The recovery gate is 0.125–0.625 ms; the immediate transition
and first post-edge sample are recorded separately.

| Pulse voltage / duration | Recovery RMS | Recovery peak | First post-edge error | Linear-input diagnostic peak |
|---|---:|---:|---:|---:|
| −0.8 V / 0.5 ms | 1.665 mV | 3.115 mV | 7.662 mV | 0.290 mV |
| −0.8 V / 3 ms | 1.665 mV | 3.115 mV | 7.662 mV | 0.290 mV |
| +0.8 V / 0.5 ms | 4.605 mV | 7.139 mV | 10.663 mV | 0.130 mV |
| +0.8 V / 3 ms | 4.629 mV | 7.177 mV | 10.748 mV | 0.165 mV |

The recovery gate failed (≤1 mV RMS and ≤5 mV peak). The 10 mV
same-polarity duration-difference gate also failed in the oracle itself:
the largest difference was 0.289 mV, so these durations are nearly at the
same plateau before release. Do not use this result to claim independent
short/long-history detection for the nominal circuit. Reference numerical
refinement, Ts/16 to Ts/32, moved at most 1.564 µV over all knots.

The static gate passed (≤1 mV), and the capacitor mutations also preserved
static outputs within 0.123 µV. Nevertheless, 0 nF and 100 nF differed
from native recovery by peaks of 101–332 mV and 34–115 mV, respectively.
Duplicating the silicon junction erased the nominal 274.390 mV plateau
asymmetry. Discrete KCL passed (≤1 nA, measured 0.633 pA max); this does not
establish continuous behavior between sample knots.

In the *separate* diagnostic, changing only the ngspice input to linear
interpolation between the same knots substantially reduced recovery error.
That is consistent with input-interpolation and discrete-integration
differences near the transition rather than a static Shockley mismatch;
it neither shifts the traces nor passes the original ZOH gate. Neither
the solver nor any production acceptance rule was changed.

## Separate duration control (2 and 96 frames)

Run `python -m scripts.check_asymmetric_clip_recovery --pulse-suite duration`.
This separately predeclared control changes only the widths to 2 and 96
frames. It retains the ±0.8 V levels, same zero prelude and 8 ms release,
1 ns native edges ending on sample knots, 48 kHz comparison clock,
Ts/16 and Ts/32 refinement (limit 10 µV), and no alignment. The recovery
measurement remains frames +6 through +30 inclusive after release. Each
product case still requires ≤1 mV RMS and ≤5 mV peak, the native
same-sign duration contrast must reach ≥10 mV, and the 0/100 nF
mutants must preserve DC at ≤1 mV but each differ by ≥10 mV at least once.
It neither replaces nor modifies the original receipt.

| Pulse voltage / frames | ZOH recovery RMS | ZOH recovery peak | Recovery result | Linear-input diagnostic peak |
|---|---:|---:|---|---:|
| −0.8 V / 2 | 0.724 mV | 1.171 mV | Pass | 0.018 mV |
| −0.8 V / 96 | 1.665 mV | 3.115 mV | Fail, RMS | 0.290 mV |
| +0.8 V / 2 | 0.736 mV | 1.136 mV | Pass | 0.014 mV |
| +0.8 V / 96 | 4.629 mV | 7.177 mV | Fail, RMS and peak | 0.165 mV |

The [separate numeric receipt](evidence/asymmetric-diode-duration-2-96.json)
shows that the independent oracle now distinguishes short from long recovery:
51.273 mV on the negative side and 279.786 mV on the positive side. Refinement
moved at most 1.473 µV. Static comparisons, discrete KCL and capacitance
mutants passed; the product still fails the four-case ZOH recovery gate.
Both runners therefore exit 1 with `status: not_matched`. The linear-input
column is a separate diagnostic, not a correction, alternate acceptance
criterion or hardware measurement.
