# Second independent exact-bit holdout

The [frozen prediction plan](native-guard-horizon-holdout-plan-2026-12-31.md)
replays completely before each actual native run. All eleven
feasible decks, 30 oriented observations, are measured. The two
guard/nominal intersection refusals (five observations) remain
uncompiled. There is no post-measurement change in component values,
rate, mapping, horizon, feedback strategy or gate.

| Diagnostic disposition | Baseline all | Nyq1 on C, baseline R/L |
| --- | ---: | ---: |
| Original 8192 observation gate (35 total) | 26/35 | 27/35 |
| Original 8192 deck gate (13 total) | 9/13 | 10/13 |
| Prospective selected horizon observation gate | 28/35 | 30/35 |
| Prospective selected horizon deck gate | 9/13 | 11/13 |
| Separate 16384 impulse comparisons | 4/5 | 5/5 |
| Original J reference observation gate, short and selected | 22/35 each | 22/35 each |

All 30 feasible observations and 11 feasible decks pass the fixed
policy with the preregistered selected horizon. The denominator
still includes five physical-guard refusals. No original short
horizon is overwritten. The low broad capacitor improves from
0.001019837 dB/0.009839798 degrees to 0.000548107 dB/
0.005629287 degrees at the original horizon. The low moderate
capacitor remains refused at the short horizon because its terminal
tail is about 3.217e-10 V/V; with the frozen 16384 horizon, the
tail settles to 3.569e-18 and Nyq1 passes at 0.000771593 dB/
0.005406845 degrees. The baseline longer capacitor still refuses
its relative implementation response (0.003268143 dB/
0.027043999 degrees). Its R/L lanes recover at the selected
horizon in both strategies. The low RC original horizon already
passes (terminal approximately 1.028e-13), so its longer predicted
horizon is conservative rather than a necessary correction.

Across 41 distinct native mode builds and 89 actual scalar
captures, all binary32 round-trip checks, independent quantizer
replays, bit corruption negatives and state witnesses agree.
All 70 extended-prefix witnesses (compiled J/C/S, actual high
input, Decimal high and decimated traces, native decimal/pre-output/
exact bits) match. The 65 independent Decimal70/90 references
have zero observed convergence difference; largest S-vs-D
difference is 3.490e-10 V/V. Largest actual native-vs-C/S peak
is 9.031e-8 V/V. Accepted policy gain/phase maxima are
0.000771593 dB/0.007728751 degrees. The original 1e-9/1e-7 V/V,
0.001 dB/0.01 degree, 1e-12 terminal tail and nominal gates remain.

All 24 oriented conservation comparisons per strategy pass,
including original and longer impulses, and all 24 resistance
mutation controls refuse. The native sum uses at most 0.364 of
its allowance under the policy (baseline 0.437); the smallest
1% resistance mutation residual is 3.270e-5 V/V. The smallest
reset negative is 0.014318 V/V. Neither this synthetic corpus nor
the modal horizon estimate establishes physical, arbitrary-input or
DAW equivalence. No production admission follows from this study.

Two complete actual reports are byte-identical (599663 bytes), SHA256
`f57f3825ef60482f6328c348fc7230731112188ab1012cd4aa52577e11df1c26`.
Twelve focused tests pass. Reproduce:

```sh
python -m scripts.check_native_guard_horizon_holdout --plan /path/to/exact-149-plan.json
```
