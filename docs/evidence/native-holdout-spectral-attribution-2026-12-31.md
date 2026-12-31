# Actual holdout spectral residual layers

The [preregistered residual attribution](native-holdout-spectral-attribution-preregister-2026-12-31.md)
measures the three remaining native relative-frequency refusals
from the [holdout](native-adaptive-holdout-2026-12-31.md) and
[tail extension](native-holdout-tail-2026-12-31.md), and four
matched positive controls. Every actual candidate-JS, stable-JS
and native trace hash matches its respective frozen report.
The instrumented executable preserves the actual compiled
source/header identity and its ordinary scalar output. Both
first-order residual roundings replay **exactly** from their
captured binary64 pre-round values on all seven observations
(1,048,576 high-rate frames and 131,072 base-rate frames in a
complete run). No new source arithmetic or gate was substituted.

| Refused observation | Native before final rounding D: max gain dB/phase degrees | Actual A: max gain dB/phase degrees | Nearest final Q: max gain dB/phase degrees |
| --- | --- | --- | --- |
| High moderate L | 0.0001611 / 0.0001534 | 0.0021063 / 0.0023349 | 0.1757774 / 0.0066346 |
| High narrow L | 0.0001494 / 0.0002637 | 0.0023231 / 0.0007016 | 0.2546160 / 0.0579012 |
| Low moderate C, extended | 0.0001407 / 0.0010882 | 0.0018597 / 0.0137490 | 0.0014491 / 0.0113077 |

The original limits are 0.001 dB and 0.01 degree. All three
pre-output D responses pass. Final first-order output rounding
is the dominant observed additional relative error, not a
failure of the wider FIR accumulator or an inadequate state
recurrence at those points. The standalone nearest binary32
projection Q is a separate diagnostic, not an impossibility
proof for a different shaped scalar sequence.

Both high-resonance inductors have their worst gain and phase
points at 20 Hz, where the reference magnitude is approximately
1.54551e-6 V/V. For high moderate L, the magnitude of A−D at
that point is 4.078e-10 V/V, compared with K−I1 2.898e-11;
for high narrow L the corresponding values are 3.869e-10 and
2.753e-11. For the extended low moderate capacitor, the worst
gain point is 20 kHz and the worst phase point 21.6 kHz
(magnitudes 2.459e-5 and 2.102e-5 V/V). A−D at these points
has magnitude 7.427e-9 and 5.257e-9, compared with K−I1
2.991e-10 and 3.705e-10. Signed contributions and the exact
complex sum are retained in the report; magnitudes alone do
not add algebraically.

The maximum normalized closure residual is 0.006433 of the
same numerical allowance; independent extended-precision DFT
differences at the selected points are at most 1.476e-14 in
complex amplitude. All four matched controls retain their
actual pass, and all three refusals retain their actual refusal.
The low broad capacitor control is near the gain limit
(0.0009423 dB) and is especially important to protect.

Next compare fixed diagnostic-only alternative output residual
filters against the same cohort and unchanged gate, including
both frequency extremes. Do not weaken the gate or reinterpret
the original qualification. This attribution does not qualify
any new implementation or establish physical/DAW behavior.

Eleven focused tests passed. Reproduce:
```sh
python -m scripts.check_native_holdout_spectral_attribution \
  --old /path/to/exact-checkpoint-133-report.json \
  --tail /path/to/exact-checkpoint-135-report.json
```

Both measured reports were byte-identical (74954 bytes), SHA256
`a228dc54f43f6fd7267b4957e5f344f57880f7e195f63886eb5d1d47bb658295`.
