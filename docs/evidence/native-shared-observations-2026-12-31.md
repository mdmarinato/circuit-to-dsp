# Shared physical state and native multi-observation host

The [preregistered shared-observation study](native-shared-observations-preregister-2026-12-31.md)
uses one actual Vult tuple-returning physical-state recurrence
and causal interpolation for each of the frozen 15 networks.
The previous observation calculations, output residuals and
decimation histories remain separate for each oriented output.
The generator explicitly checks equality of the original
scalar recurrence prefix and updates before namespacing the
observation suffixes. There is no duplicate state advance.

All 40 oriented outputs (10 RC and 30 RLC) reproduce both
candidate-JS and native raw traces exactly for the original
impulse and nonimpulse. Each tuple compiler's actual return
getters are used, with one kernel call per internal sample;
the counter is checked by the native and JS renderers.

| Frozen check | Qualified |
| --- | ---: |
| Networks and all oriented outputs | 15/15, 40/40 |
| Candidate JS and native trace identities (two stimuli each) | 160/160 |
| Native partition and fresh-initialization matches | 40/40 |
| Deliberate reset negatives | 40/40 |
| Deliberate cyclic output permutation negatives | 80/80 |
| Raw original and shared candidate conservation | 15/15 |

The minimum deliberate-reset peak difference was 0.0580224
V/V. Shared candidate JS sums match the raw causal wire to
at most 2.221e-16 V/V; all original conservation records,
including omission negatives and their raw native sum
identities, are reproduced. The original scalar reference
gate still qualifies **36/40**, while the separately
[qualified independent reference](native-independent-reference-2026-12-31.md)
qualifies **40/40**. Neither status is silently changed; all
native frequency, waveform, nominal and state checks are
measured with the same limits.

## Structural work

The shared actual kernel advances 1,228,800 times across the
two stimuli and 15 decks, compared with 3,440,640 separate
scalar advances (one physical state per deck versus one per
output). Interpolation taps and delay are unchanged. With
N outputs and H taps, the original host executes 2*N*H
FIR multiplications per base frame, and the shared host
(N+1)*H: only the interpolation is shared, not independent
decimators. Across the frozen common-rate population, the
summed structural FIR count drops from 35,920 to 24,375
multiplications per base frame (32.14% less). This is a
structural operation estimate, not measured CPU time or an
universal deadline guarantee.

Sixteen focused tests passed. Reproduce:

```sh
python -m scripts.check_native_shared_observations \
  --prior /path/to/exact-checkpoint-122-report.json \
  --alternative /path/to/exact-checkpoint-127-report.json
```

The tuple realization is diagnostic only. A separate prospective
raw ABI test is required for mono input with multiple ordered
voltage outputs; no stereo/surround or stable product claim
follows from these standalone results.

Both complete actual reports were byte-identical (150401 bytes),
SHA256
`ec1af8d5977b4376ed9aced7da7905cc1b29709ad01e7d240ed9a9ec6c4f22f2`.
