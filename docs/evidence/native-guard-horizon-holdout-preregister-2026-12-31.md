# Preregistered second independent exact-bit holdout

The [wider exact-bit policy](native-bits-policy-2026-12-31.md)
and [raw ABI policy](native-shared-bits-abi-2026-12-31.md) verify
the capacitor Nyq1 / resistor-inductor baseline selection on
previously observed components. Freeze a genuinely new 13-deck,
35-observation cohort before measuring any selected response;
all components are synthetic diagnostic values:

| Deck | R (ohm) | L (H) | C (F) |
| --- | ---: | ---: | ---: |
| RC low | 68000 | — | 100e-9 |
| RC middle | 6800 | — | 12e-9 |
| RC high | 820 | — | 10e-9 |
| RC slow | 150000 | — | 1e-6 |
| RLC low broad | 330 | 0.39 | 12e-6 |
| RLC low moderate | 82 | 0.39 | 12e-6 |
| RLC low narrow | 15 | 0.39 | 12e-6 |
| RLC middle broad | 560 | 0.047 | 150e-9 |
| RLC middle moderate | 180 | 0.047 | 150e-9 |
| RLC middle narrow | 39 | 0.047 | 150e-9 |
| RLC high broad | 1500 | 0.0068 | 11e-9 |
| RLC high moderate | 300 | 0.0068 | 11e-9 |
| RLC high narrow | 68 | 0.0068 | 11e-9 |

Use the same actual ngspice nominal reference and independent physical
impedance divider, frequency grid, 0.5 dB/1 degree nominal target,
all four internal rates (48/96/192/384 kHz) and ordinary/prewarp
mappings. Evaluate and retain all 280 candidate observations and the
original physical-state guard for each, including refusals. Freeze
the complete prediction plan before actual compiled selection tests.
Choose the first rate/mapping satisfying **both** nominal eligibility
and original physical guard for every lane (ordinary first on a tie).
Keep the nominal-only selection and scalar minima separately. No
common feasible pair is a prospective refusal, not a reason to
relax the existing pole margin, change components or fall back after
measuring. Do not compile a refused pair.

Every selected network gets the identical original 8192-sample
impulse and 4096-sample nonimpulse. Before capture, additionally
compute an estimated settlement horizon from the maximum original
physical pole magnitude rho across all orientations:
ceil(log(1e-14)/log(rho)/factor) + 320 base samples, where the
320 reserve covers the existing 64-frame delay and final 256-sample
tail window. If rho is zero, use the reserve alone. Choose the
first of 8192, 16384, 32768 at least that estimate; cap at 32768
and explicitly record if the estimate exceeds the cap. This is a
modal-decay heuristic, not a proved amplitude envelope or an
alternative tail criterion. Measure the bounded longer impulse only
if selected; compare its exact original prefix. Keep short and
selected horizon outcomes separately even if both pass.

Use the fixed baseline for all observations and the fixed policy
Nyq1 for C / baseline for R,L; do not choose per-circuit filters.
For actual native output require direct emitted binary32 bits,
decimal round-trip witnesses, independent quantizer replay, bit
corruption controls, fresh state, partition equality, reset
negative and exact upstream pre-output sums across strategies.
Do not use parsed decimal binary64 as the actual waveform.
Evaluate actual compiled candidate/original/stable JS and an
independent 70/90-digit Decimal physical recurrence on the actual
binary64 interpolated input with extended-precision FIR decimation;
keep all prior 1e-9/1e-7 reference/waveform, 0.001 dB/0.01 degree
implementation, 1e-12 final-256 tail, nominal and precision checks.
Keep original J reference decisions separately. Verify oriented
voltage sums against causal wire for each deck and horizon, preserve
omitted-lane and 1% resistance perturbation negative controls.
Repeat complete predictions and actual reports. No changes to
production profiles, release status, original measured refusals,
hardware or DAW claims.
