# Sallen-Key long-duration migration study: near-Nyquist falsifier

[Roadmap](../roadmap.md) · [Preregistration](sallen-product-migration-preregister-2026-12-30.md)

The population and thresholds were frozen before the first run.
A standalone public wrapper/reset check was subsequently added,
without changing the inputs or accepting any failed metric. Retain
all 18 cases, all three refusal controls, and the originally
measured 12-digit ordinary source for comparison.

    python -m scripts.check_sallen_product_migration

The original checked product accepts all 18 value/order cases.
The positive-delta compensated observable recurrence passes
**15/18** independent long-duration cases; it is not eligible for
an unqualified default migration. The remaining failures occur
near the alternating-pole (high analog corner) regime. All three
negative controls refuse out-of-scope export without a destination.
The script returns incomplete (exit 1).

The 65,536-frame bounded step/alternating/noise/silence input and a
64-/96-digit decimal direct-difference reference expose native
precision faults that were not exercised by the earlier 4096
samples. The decimal references agree exactly when converted to
binary64 for this population. Actual results:

| Case | Ordinary native vs JS (V) | Positive delta native vs JS (V) | Status |
| --- | ---: | ---: | --- |
| Reference | 1.868e-7 | 1.491e-8 | passed |
| Asymmetric | 1.032e-6 | 1.525e-8 | passed |
| Low corner | 1.160e-4 | 1.496e-8 | passed |
| High corner | 1.626e-8 | 1.956e-8 | passed |
| Slow overdamped | 3.519e-5 | 4.561e-9 | passed |
| Slow underdamped | 2.059e-4 | 2.344e-8 | passed |
| Mid overdamped | 7.600e-7 | 1.586e-8 | passed |
| Mid high Q | 1.001e-6 | 4.608e-8 | passed |
| R ratio 47 | 2.299e-7 | 1.530e-8 | passed |
| R ratio 47 swapped | 2.299e-7 | 1.530e-8 | passed |
| Fast overdamped | 4.470e-8 | 7.450e-8 | passed |
| Fast high Q | 7.287e-7 | 1.851e-6 | failed |
| Above Nyquist | 6.577e-6 | 6.485e-6 | failed |
| High corner low Q | 5.960e-8 | 9.295e-8 | passed |
| Near repeated pole | 9.905e-7 | 1.523e-8 | passed |
| Scaled impedance | 1.868e-7 | 1.491e-8 | passed |
| Reference reversed | 1.868e-7 | 1.491e-8 | passed |
| Above Nyquist reversed | 6.577e-6 | 6.485e-6 | failed |

The slow-corner candidate improves the native error by over three
orders of magnitude without changing the independent circuit
reference, while the high-corner failures preserve the 1e-7 V
native waveform limit. Fast high Q and above Nyquist also miss
the independent native impulse bound. All JS comparisons against
the decimal reference meet 1e-10 V; high-frequency precision is
not yet a credible float32 migration.

The measured ordinary compiled filter and process contexts each
occupy 8 bytes, and the compensated candidate contexts occupy
24 bytes (standalone compiler/platform only). The public wrapper
probe calls process/filter_sample, note/control callbacks, reset,
and a separate silent channel. This verifies an actual compilation
and state isolation/init, not a DAW host or runtime performance
benchmark.

    python -m unittest discover -s tests -p test_sallen_product_migration.py -v

The failure is real evidence that an experimental default
replacement is premature. Next, derive a complementary recurrence
conditioned around the alternating pole for high analog corners.
Preserve the above-Nyquist control and all existing cases, add
prospective held-out cases around the mathematical selection
boundary, then retest both targets and existing guards. Do not
remove the existing experiment or change the ordinary product until
the falsifiers qualify. No physical, hardware, browser or DAW
claims.
