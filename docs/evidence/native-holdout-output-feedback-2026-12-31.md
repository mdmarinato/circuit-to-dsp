# Measured final-output residual filters

The [frozen comparison](native-holdout-output-feedback-preregister-2026-12-31.md)
executed all 56 observation/filter pairs with actual compiled Vult
and the native host, using the fixed impulse horizons and nonimpulse
stimulus. The compiled source/header identity, original reference
hashes and baseline output hashes match the previous reports.
Every pre-output binary64 trace matches the corresponding baseline
for both stimuli, and every output-rounding replay agrees with the
captured scalar converted to binary32. All pairs were measured;
no original refusal or threshold is removed.

| Filter | Targets recovered (3) | Controls preserved (4) |
| --- | ---: | ---: |
| baseline | 0 | 4 |
| dc2 | 0 | 3 |
| nyq1 | 1 | 4 |
| nyq2 | 1 | 3 |
| ends1 | 0 | 4 |
| ends2 | 0 | 3 |
| dc_high | 0 | 4 |
| dc2_high | 0 | 3 |

No global winner. Nyq1 is the only tested variant that recovers a
target without losing a matched control: low moderate RLC C
(0.000741074 dB / 0.002784160 degrees, down from 0.001859665 dB /
0.013748966 degrees). Nyq2 also recovers that target but refuses
the high narrow R control (0.011923914 degrees). All variants
still refuse both high-resonance L relative-frequency cases. DC2
reduces their worst phase errors to about 0.000104 and 0.000106
degrees, but the gain errors remain 0.002399 and 0.002965 dB.

**Measurement limit:** the existing host writes its scalar with
ten significant decimal digits. This round checks exact binary32
round-trip, but the frequency analysis uses the parsed binary64
decimal, not the exactly decoded binary32 magnitude. The difference
may be significant at extremely small transfer magnitudes.
Separately measure this transport residual using the actual emitted
scalar bits; do not reinterpret these historical gate decisions.
The alternative filter has not been qualified across the wider
population, plugin callbacks or hardware.

Two complete runs were byte-identical (251612 bytes), SHA256
`712e62605b3fd24640f7bf026b0a2892462209ff3338d42d5358dd934f50f44f`.
Ten focused tests passed.

```sh
python -m scripts.check_native_holdout_output_feedback \
  --old /path/to/exact-checkpoint-133-report.json \
  --tail /path/to/exact-checkpoint-135-report.json \
  --spectral /path/to/exact-checkpoint-137-report.json
```
