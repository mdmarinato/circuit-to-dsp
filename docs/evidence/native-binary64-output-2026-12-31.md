# Actual raw binary64 final-output diagnostic

The [preregistered binary64 comparison](native-binary64-output-preregister-2026-12-31.md)
measures all 91 frozen lane-stimuli from the four selected decks.
The actual compiled native host returns binary64 and writes its
IEEE-754 bits as eight little-endian bytes per sample. All 91 raw
bit hashes equal the earlier pre-output accumulator witnesses.
The generated Vult binary32 state and input/interpolation/high-rate
rounding path, C/S/J reference trace hashes and physical precision
evidence are unchanged. Only the last host binary32 output
projection and residual state are absent. This is **not a full
binary64 internal circuit kernel**.

| Input amplitude | Prior bounded binary32 lanes / decks | Actual binary64 lanes / decks |
| ---: | ---: | ---: |
| 0.02 | 11/11, 4/4 | 11/11, 4/4 |
| 0.2 | 11/11, 4/4 | 11/11, 4/4 |
| 0.4 | 11/11, 4/4 | 11/11, 4/4 |
| 1.0 | 11/11, 4/4 | 11/11, 4/4 |
| 1.6 | 9/11, 3/4 | 11/11, 4/4 |
| 2.0 | 7/11, 2/4 | 9/11, 3/4 |

All four higher-amplitude high-narrow C/L binary32 refusals recover
under this separate raw output diagnostic. The remaining two
amplitude 2.0 low moderate C/L independent-reference precision
refusals are preserved (S-vs-Decimal and C-vs-S exceed 1e-9).
The actual binary64 waveform and coherent comparisons pass on
those two, but are insufficient to qualify the full diagnostic.
Likewise the three original short low moderate impulse lanes remain
refused for the unchanged tail/precision spectral gate. The three
separately extended impulses pass; selected-horizon lanes and
decks are 11/11 and 4/4, original short 8/11 and 3/4.

All 66 sustained coherent comparisons pass; the largest gain/phase
errors versus C/S are 0.000045600 dB and 0.000419640 degrees.
The largest actual binary64 waveform error against C/S on all 91
captures is 3.204e-8 V/V (unchanged 1e-7 allowance). Accepted
impulse gain/phase maxima are 0.000241787 dB/0.000656012 degrees.
All 91 bit corruption and partition/fresh/reset witnesses and all
12 short-versus-extended prefix hashes agree. Smallest reset
negative is 0.00178735 V/V. All 33 oriented sums and 1% resistance
mutation negatives pass under the same limits; maximum native sum
consumes 0.130 of allowance.

Actual standalone binary64 output solves the measured *final
output representation* limitation without a threshold change.
It establishes neither a complete binary64 internal simulation,
arbitrary amplitudes nor an advertised CLAP/VST3 64-bit sample API.
Next verify shared raw binary64 identity and actual existing plugin
64-bit capability before considering a separately-owned diagnostic
raw plugin wrapper. The historical binary32 and short-horizon
refusals remain unchanged. No production, release, DAW or hardware
claim. Two complete actual reports are byte-identical (366462 bytes), SHA256
`a6123e41c714f82be8a4ea3177f5c8d832a2465acf20189ab01baecaddf7f71a`.
Nine focused tests pass.

```sh
python -m scripts.check_native_binary64_output \
 --plan /path/to/exact-149-plan.json --scalar /path/to/exact-150-report.json \
 --wider /path/to/exact-158-report.json --sweep /path/to/exact-160-report.json
```
