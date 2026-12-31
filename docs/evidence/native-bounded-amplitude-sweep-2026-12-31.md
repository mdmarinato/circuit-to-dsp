# New bounded-carry amplitude sweep

The [preregistered sweep](native-bounded-amplitude-sweep-preregister-2026-12-31.md)
measures all four selected decks, eleven oriented observations
at each of six genuinely new synthetic binary32 amplitudes (66
lane-stimuli per strategy, 132 actual captures). Both strategies
use the frozen rate/mapping, output mode, actual upstream generated
identity and pre-output stream. All scalar bits/debt/flags replay
independently, all state and corruption controls pass, and all
Decimal70/90 references converge identically.

| Input amplitude | Unbounded lanes / decks | 70 nV carry lanes / decks | Bounded cap-impossible samples |
| ---: | ---: | ---: | ---: |
| 0.02 | 11/11, 4/4 | 11/11, 4/4 | 0 |
| 0.2 | 11/11, 4/4 | 11/11, 4/4 | 0 |
| 0.4 | 11/11, 4/4 | 11/11, 4/4 | 0 |
| 1.0 | 9/11, 3/4 | 11/11, 4/4 | 0 |
| 1.6 | 9/11, 3/4 | 9/11, 3/4 | 2167 |
| 2.0 | 5/11, 0/4 | 7/11, 2/4 | 3229 |

The fixed bounded policy passes 60/66 new lane-stimuli and 21/24
whole-deck comparisons, versus 56/66 and 18/24 for unbounded.
There is no claim about amplitudes between samples. The observed
full-qualification amplitudes extend through 1.0. Across all
bounded captures (including refusals), 15,755 corrections, 331
debt saturations and 5,396 cap-impossible samples are measured;
none of those impossible samples occur at or below 1.0.
All 24 bounded conservation and resistance-mutation controls
pass; unbounded conservation refuses two high-narrow deck sums
at 1.6 and 2.0 (all mutation controls detected).
The largest bounded native sum consumes 0.796 of its unchanged
allowance, versus 1.406 unbounded. Accepted bounded waveform
maximum is 7.907e-8 V/V and coherent gain/phase maxima
0.000352773 dB/0.002187820 degrees.

## Refusal attribution

The high narrow C/L amplitude 1.6 and 2.0 waveform refusals
remain. At those four lane-stimuli, the actual output amplitude
reaches 3.8766–3.8852 V/V at 2.0, and nearest binary32 to D
cannot always meet the internal 70 nV cap. In addition, each has
samples for which **no binary32 code can meet both existing
1e-7 C/S waveform intervals**:

| High narrow lane/stimulus | Cap-impossible samples | Joint C/S binary32 impossible samples | Best observed bounded actual C/S peak error (V/V) |
| --- | ---: | ---: | ---: |
| C 1.6 | 672 | 254 | 1.347139e-7 |
| L 1.6 | 1495 | 537 | 1.315477e-7 |
| C 2.0 | 1207 | 489 | 1.356981e-7 |
| L 2.0 | 2022 | 859 | 1.405484e-7 |

These counts answer different questions; do not assume they are
the same sample sets. The actual pre-output D-vs-S peak is at
most 3.204e-8 on these four, so output representation is a
distinct difficulty, and the bounded L coherent response also
refuses at both higher amplitudes. No original gate is relaxed.

At input amplitude 2.0 the low moderate C and L lanes have
additional independent-reference refusals: S-vs-Decimal is
1.053717e-9 and 1.127432e-9, and C-vs-S also exceeds 1e-9.
Actual bounded C/S waveform and coherent comparisons do pass
there, but the precision gate does not. This is separate from
binary32 output feasibility. All 132 state witnesses pass, with
smallest reset negative 0.00178735 V/V.

The next separate diagnostic should capture the actual binary64
pre-output as a raw 64-bit value on the high-amplitude refusals,
rather than weakening the scalar limit, and retain the separate
reference precision refusals. Raw CLAP/VST3 64-bit capability
would require actual host verification; this scalar study does
not claim that capability or authorize any product/release.

Two complete reports are byte-identical (743083 bytes), SHA256
`f50faaa5c555fa6ddb31fd5e76d07b472927b7f57ac8c4796d44641ad51b913c`.
Ten focused tests pass.

```sh
python -m scripts.check_native_bounded_amplitude_sweep \
 --plan /path/to/exact-149-plan.json --wider /path/to/exact-158-report.json
```
