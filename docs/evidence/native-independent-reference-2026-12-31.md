# Stable independent compiled-JS reference: complete diagnostic cohort

The [preregistered reference experiment](native-independent-reference-preregister-2026-12-31.md)
uses an independently derived implicit trapezoidal branch
equation in actual compiled Vult JS, with physical capacitor
voltage and unscaled branch current. It neither constructs
the ordered pair state nor executes the original polynomial
recurrence. The two previous independent studies
([common-rate cohort](native-adaptive-rate-2026-12-31.md) and
[Decimal attribution](native-js-roundoff-attribution-2026-12-31.md))
remain unchanged.

All 15 networks and 40 selected oriented outputs are frozen
at their previous common rates: 5 RC at 192 kHz ordinary,
10 RLC at 384 kHz ordinary. Each original measurement,
including its compiled J/C/native source and trace hashes,
nominal and mapped implementation metrics and partition/reset
witness, reproduces exactly. The original 36/40 qualified
outputs and 13/15 complete networks are retained with all four
old refusals.

The independent reference (S) was compiled and compared on
both actual stimuli against high-precision Decimal
difference-equation output (D) using identical interpolator
input and independent long-double decimation. The 70 and
90-digit results agree exactly after the specified rounding.
All S and D frequency and tail checks pass independently.

| New diagnostic gate | Qualified | Worst measured error |
| --- | ---: | ---: |
| S vs D (1e-9 V/V) | 40/40 | 1.411755e-10 V/V |
| Candidate JS vs S (1e-9 V/V) | 40/40 | 1.411935e-10 V/V |
| Native vs S (1e-7 V/V) | 40/40 | 4.288094e-8 V/V |
| S relative implementation (0.001 dB/0.01 degree) | 40/40 | 7.269e-9 dB / 1.291e-6 degree |
| D relative implementation | 40/40 | 8.315e-9 dB / 4.306e-10 degree |
| All alternative diagnostic gates, including original native and nominal checks | 40/40 | unchanged |

The original direct-form J compared with S differs by as much
as 1.116699e-9 V/V, consistent with the independently
attributed original recurrence discrepancy. It is not
retrospectively treated as an original qualification pass.

All 15 S oriented-voltage sums preserve the raw causal wire
on both stimuli; maximum sum error 2.221e-16 V/V. Deliberately
omitting the last output and replacing that output with an
independently computed 1% resistance perturbation are refused
on all 30 witnesses each (minimum respective sum errors
0.1457460 V/V and 0.0002066773 V/V). The original conservation
records reproduce exactly. These controls distinguish a
common-rate output sum from an inconsistent independently
altered branch.

Twelve focused unit tests passed. Reproduce:

```sh
python -m scripts.check_native_independent_reference \
  --prior /path/to/exact-checkpoint-122-report.json
```

The alternative diagnostic passes the entire sampled cohort
without weakening any numerical limit. It is not a code
change to the stable export or reference, a physical validation,
a DAW qualification or approval to publish a new product
profile.

Both complete experiments produced byte-identical 151697-byte
reports, SHA256
`1eb31f333c391729e1990c1e6c5d64507be39955e8fab4ff58c68dd60823e7f0`.
