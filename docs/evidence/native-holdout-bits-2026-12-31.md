# Actual binary32 scalar versus decimal transport

The [preregistered bit attribution](native-holdout-bits-preregister-2026-12-31.md)
measured all 56 filter/observation pairs and both stimuli with
the actual emitted scalar copied to uint32_t before serialization.
All historical decimal and pre-output hashes, upstream compiled
identities, JS hashes, decimal gate decisions and state witnesses
reproduced exactly. All 112 decimal round-trips and independent
quantizer replays agree with the emitted bits, and all 112 deliberate
one-bit corruptions are detected by both witnesses.

| Filter | Historical targets/controls | Exact-bit targets/controls |
| --- | --- | --- |
| baseline | 0/3, 4/4 | 2/3, 4/4 |
| dc2 | 0/3, 3/4 | 1/3, 3/4 |
| nyq1 | 1/3, 4/4 | 1/3, 4/4 |
| nyq2 | 1/3, 3/4 | 1/3, 3/4 |
| ends1 | 0/3, 4/4 | 1/3, 4/4 |
| ends2 | 0/3, 3/4 | 1/3, 3/4 |
| dc_high | 0/3, 4/4 | 2/3, 4/4 |
| dc2_high | 0/3, 3/4 | 2/3, 3/4 |

The baseline exact binary32 values recover both high-resonance
inductors in this separate diagnostic, although neither passed
the historical decimal-based gate:

| Observation | Historical gain dB / phase deg | Exact bit gain dB / phase deg |
| --- | --- | --- |
| High moderate L | 0.002106254 / 0.002334912 | 0.000158543 / 0.002355786 |
| High narrow L | 0.002323061 / 0.000701650 | 0.000131523 / 0.000685335 |
| Low moderate C | 0.001859665 / 0.013748966 | 0.001853331 / 0.013761596 |
| Low moderate C, Nyq1 | 0.000741074 / 0.002784160 | 0.000741577 / 0.002767337 |

At 20 Hz the baseline high moderate L actual quantization E−D
has complex magnitude 5.941e-11 V/V, whereas the decimal transport
A−E is 4.030e-10 V/V. For high narrow L the respective magnitudes
are 1.181e-11 and 3.899e-10. Thus the decimal serialization, despite
round-tripping correctly to binary32, dominates the apparent gain
refusal when its decimal is directly parsed as binary64. This further
resolves the earlier attribution of A−D; it is not exclusively
quantizer error. The low moderate capacitor's refusal remains
present in the actual scalar sequence, and Nyq1 still recovers it.
DC2 clears both inductor frequency gates, but the high narrow
inductor still refuses its absolute impulse comparison (1.2244e-7
V/V against candidate, above 1e-7). No global filter clears all
seven, and the per-output mixed choice
is a hypothesis selected on these observations, not independent
qualification.

All 56 spectral telescopes close (worst 0.010459 of the existing
allowance), and the worst extended DFT difference is 1.476e-14.
All historical gates, five pole-guard blocks and earlier finite
horizon dispositions remain unchanged. Next evaluate a prospectively
fixed output-dependent policy with exact-bit transport across the
wider frozen population. No product or plugin change.

Two complete actual reports were byte-identical (807879 bytes), SHA256
`75c730af824ebc8ad36cd0ecd0df9080764bf3789ea95dcb817a9c0e01b2fb63`.
15 focused tests passed (five bit-capture tests and ten prior
feedback, attribution and tail tests). Repeat:

```sh
python -m scripts.check_native_holdout_bits \
  --old /path/to/exact-checkpoint-133-report.json \
  --tail /path/to/exact-checkpoint-135-report.json \
  --spectral /path/to/exact-checkpoint-137-report.json \
  --output /path/to/exact-checkpoint-139-report.json
```
