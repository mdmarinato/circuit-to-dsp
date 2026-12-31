# Guarded weak RLC: long independent reference only

The [preregistered study](mna-guarded-rlc-reference-preregister-2026-12-30.md)
used the original dyadic step/noise input and appended zeros, not a new
product or changed capture limit. Reproduce with
`python -m scripts.check_mna_guarded_rlc_reference` from the repository
root. The 16384-sample full trapezoidal reference and 524288-sample
series impedance divider are separate calculations.

## The product guard remains intact

The original 0.47 ohm, 100 mH, 100 nF case still raises
`Two-state coefficient or pole exceeds experimental bounds.` Both actual
opt-in CLI flags, `--mna-audit-rlc` and `--mna-kernel-rlc`, returned
1 with that reason and no destination. No reduced candidate was
generated. The 47 ohm, 10 mH, 100 nF control is accepted. An exact
comparison initially found a one-ULP discrepancy in C only: the parser's
binary64 literal multiplication (100 times 1e-9) differs from the
nominal 1e-7 by 1.3234889800848443e-23. Independently stamping the
authored binary64 literal conversion gives identical G, C, B and node
map to the checked control. The nominal descriptor and Decimal
reference both retain nominal physical values, with the measured
difference recorded rather than waived.

## Finite reference observations

All six intended physical-unit observations passed the modal diagnostic,
the Decimal convergence check and the prefix comparison. Decimal
64 and 96 digits produced identical float64 traces for all six.
The largest measured prefix error was 4.627374872168133e-15 V/V
(0.0027700595146674784 of the preregistered diagnostic allowance).

The following are sample indices, not durations or a proof of an
infinite interval. OUT and C voltage agree for this series order.
The last above threshold is measured from the long finite Decimal
reference; the estimated quiet index was fitted at the original
short-tail start, not from the long reference.

| Case / observation | Threshold | Estimated first quiet | Last above threshold |
| --- | ---: | ---: | ---: |
| Weak OUT/C (V/V) | 1e-10 | 466405 | 466396 |
| Weak OUT/C (V/V) | 1e-8 | 371321 | 371309 |
| Weak I (A/V) | 1e-10 | 323779 | 323735 |
| Weak I (A/V) | 1e-8 | 228696 | 228663 |
| Control OUT/C (V/V) | 1e-10 | 2532 | 2529 |
| Control OUT/C (V/V) | 1e-8 | 2428 | 2425 |
| Control I (A/V) | 1e-10 | 2402 | 2398 |
| Control I (A/V) | 1e-8 | 2297 | 2294 |

Weak terminal voltage was 4.71118885974538e-12 V/V and current
-3.813174315751714e-15 A/V at index 524287. Every weak estimate
exceeds the original 16384-sample finite diagnostic and lies inside
the long reference. All measured estimates are consistent with the
long capture. This explains why a much longer reference is useful;
it does not establish reduced-coefficient conditioning, target
precision, candidate waveform or product qualification for the
guarded case. Defaults, guards, capture limits and exports remain
unchanged.
