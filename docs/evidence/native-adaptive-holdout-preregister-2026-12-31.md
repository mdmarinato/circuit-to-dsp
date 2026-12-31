# Preregistered out-of-sample common-rate holdout

The [40/40 independent reference cohort](native-independent-reference-2026-12-31.md)
and [shared diagnostic ABI](native-shared-abi-2026-12-31.md)
are bounded to the previous fixed decks. Before considering
a wider contract, challenge the same prospective common-rate
policy on new synthetic physical component combinations covering
low, middle and near-edge resonances, damping extremes, and
one intentionally slow RC tail. Freeze the following 13 decks,
35 oriented voltage observations, independently of the earlier
nominal-plus-tolerance draws.

| Deck | R (ohm) | L (H) | C (F) |
| --- | ---: | ---: | ---: |
| RC low | 100000 | — | 68e-9 |
| RC middle | 8200 | — | 10e-9 |
| RC high | 1000 | — | 8.2e-9 |
| RC slow tail | 100000 | — | 1e-6 |
| RLC low broad | 220 | 0.253 | 10e-6 |
| RLC low moderate | 56 | 0.253 | 10e-6 |
| RLC low narrow | 13 | 0.253 | 10e-6 |
| RLC middle broad | 1100 | 0.0633 | 100e-9 |
| RLC middle moderate | 270 | 0.0633 | 100e-9 |
| RLC middle narrow | 68 | 0.0633 | 100e-9 |
| RLC high broad | 1500 | 0.0099 | 10e-9 |
| RLC high moderate | 330 | 0.0099 | 10e-9 |
| RLC high narrow | 82 | 0.0099 | 10e-9 |

Use the existing independent impedance-divider and actual
ngspice reference, exact original frequency-grid construction
for each deck, 20–20000 Hz nominal target 0.5 dB/1 degree
and 21600 Hz edge observation. Evaluate all four rates
48/96/192/384 kHz and two mappings before any compiled
measurement: 280 causal base-rate output predictions.
Freeze the full plan and choose the smallest common
rate/mapping for which every output qualifies, ordinary on
an equal-rate tie. Keep scalar minima separately. No common
pair is a counted prospective refusal, with no substituting
a higher untested rate or different component value.

For each selected deck execute actual original JS, ordered
joint native JS and C++, the original absolute/frequency/tail/
nominal/state gates and raw oriented conservation using the
unchanged previous thresholds. Keep the original qualification
distinct from a second stable independent JS reference
(implicit physical-state equations) checked against Decimal
70/90-digit independent difference equations on the actual
binary64 interpolator input and long-double causal FIR.
The latter uses the same frozen mapping constant: exact
2*rate for ordinary, exact binary64 mapped k for prewarp.
Require S-vs-D and C-vs-S 1e-9 V/V, native-vs-S 1e-7 V/V,
frequency/tail and other original gates, plus S raw
conservation and omission/resistance perturbation controls.
Every selected output's old and alternative statuses remain
visible. Preserve and distinguish predicted refusal, measured
numerical refusal (including slow tail), and blocked
implementation/tool failures. No truncating the comparison,
relaxing any threshold, retuning selected pairs or altering
the stable profile.

Repeat the full measured cohort and predictions. This is
out-of-sample diagnostic evidence, not a guarantee for an
arbitrary network or permission to change production defaults,
publish a plugin, or claim physical/DAW equivalence.
