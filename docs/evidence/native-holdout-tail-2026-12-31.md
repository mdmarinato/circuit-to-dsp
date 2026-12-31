# Holdout pole feasibility and bounded impulse extension

The [preregistered pole and tail audit](native-holdout-tail-preregister-2026-12-31.md)
replays the fixed [out-of-sample cohort](native-adaptive-holdout-2026-12-31.md)
with the unchanged physical-state safety margin. It separates
candidate-rate feasibility from finite capture.

All 280 predicted observations were independently checked against
the actual coefficient, pole and target-rounding guard. 266/280
pass the original physical guard, and 117/280 pass both it and
the separate nominal target. Eleven decks have a feasible common
pair (all unchanged from their prior selection); neither RC slow
tail nor low-resonance narrow RLC has any pair satisfying both
constraints. Their selected pole radii (0.9999479180 and
0.9999330968) exceed the unchanged 0.9999 margin. These decks
were **not compiled**, and none of their five original blocked
outputs is promoted.

## Longer finite impulse, actual matched traces

For the low broad and low moderate RLC decks, all six observations
at their original 384 kHz ordinary pair were captured for 32768
base frames by extending the original 8192-frame impulse with
exact zero input. All 24 original-prefix trace hashes (original
J, candidate C, independent S, actual native N) and all recorded
candidate/native/stable compiler identities match exactly.

All six extended observations pass the terminal 256-frame
1e-12 V/V tail limit in all four layers (largest terminal peak
approximately 3.856e-35 V/V). With the tail settled, the separate
native implementation frequency gate passes five of six:

| Deck | C: max dB / degrees | R: max dB / degrees | L: max dB / degrees |
| --- | --- | --- | --- |
| Low broad | 0.000942255 / 0.00301338 | 0.000004642 / 0.000013262 | 4.873e-8 / 1.727e-6 |
| Low moderate | **0.001859665 / 0.013748966** | 0.000007060 / 0.000055743 | 3.069e-7 / 1.709e-6 |

The original 0.001 dB / 0.01 degree limit still refuses the
moderate capacitor even after the tail no longer dominates.
The separate extended stable-reference impulse qualification
passes 5/6, versus 2/6 for the original J reference, preserving
the actual absolute allowances (1e-9 candidate vs JS,
1e-7 native vs JS). This is a longer impulse-only diagnostic,
not an override of an original output or deck refusal, and
does not recompute the original nonimpulse qualification.

The raw C/S/N oriented sums match the causal binary64 wire
within their respective derived bounds for both decks; the
original J sums still fail at 4.142e-9 and 2.440e-8 V/V.
All eight omission controls refuse, minimum error above
0.9748 V/V. The comparison never removes declared delay.
The two high-resonance prewarp inductor frequency refusals
from the holdout remain separate and were not changed.

Eleven focused tests passed. Reproduce:

```sh
python -m scripts.check_native_holdout_tail \
  --prior /path/to/exact-checkpoint-133-report.json
```

No limit, original capture result, production kernel, rate
policy or stable profile changed. Further work must attribute
the remaining three native relative-frequency refusals without
weakening their gates.

Both actual reports were byte-identical (111730 bytes), SHA256
`71903e4e00e664a62a866d80b08916cef75a9e05bd90bf8eda444ee91591277d`.
