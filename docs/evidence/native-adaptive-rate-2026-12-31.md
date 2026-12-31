# Common-deck nominal-rate selection: measured native cohort

The [preregistered common-rate study](native-adaptive-rate-preregister-2026-12-31.md)
reproduces all 15 exact original network records from the
[checkpoint 100 mapping study](nominal-rate-fidelity-2026-12-31.md).
Independent ngspice references and the causal image-sum model
evaluate all 320 base-rate output/rate/mapping predictions
before compiling the selected kernels. The complete prospective
selection plan has SHA256
`96cacbeb043b9f060eb3746fc91c287a5d9c356c866d752304bc210b227f673d`.
155 of the 320 candidate observations met the separate nominal
limits.

| Family (five decks each) | Common pair | Separate scalar minima, diagnostic only |
| --- | --- | --- |
| RC | 192 kHz ordinary | C 192 kHz ordinary, R 48 kHz ordinary |
| Moderate RLC | 384 kHz ordinary | C 384 kHz ordinary, R/L 192 kHz ordinary |
| Higher-Q RLC | 384 kHz ordinary | C 384 kHz ordinary, R 192 kHz prewarp, L 96 kHz prewarp |

All 15 decks had a common eligible pair. The selected factor sum
across the separately rendered outputs is 280 (versus 320 if all
outputs used 8x and 175 if each selected its own scalar model).
That is a structural factor estimate, not a measured CPU cost
or a recommendation to combine different rates across a deck.

## Actual measured population

All 40 selected outputs render the original direct-form compiled
JS, candidate ordered-state compiled JS and actual joint
residual-feedback native host; all 40 preserve irregular partition
and fresh traces and detect deliberate reset. No selected pair
was swapped after measurement.

| Independent gate | Pass |
| --- | ---: |
| Native absolute waveform (1e-7 V/V) | 40/40 |
| Native relative implementation/impulse tail | 40/40 |
| Actual aligned nominal accuracy (0.5 dB / 1 degree) | 40/40 |
| Candidate JS vs original JS (1e-9 V/V, unchanged separate gate) | 36/40 |
| Full output qualification | 36/40 |
| Full deck qualification | 13/15 |

Worst actual nominal errors were 0.317817 dB and 0.435889
degrees. Worst native implementation errors were 0.000092306
dB and 0.000458619 degree; maximum absolute native difference
from original JS 4.281e-8 V/V. The four **retained refusals** are
not caused by these native or nominal limits. They miss the
absolute agreement between the two compiled JS formulations:

| Higher-Q RLC draw / output, 384 kHz ordinary | Impulse JS discrepancy V/V | Nonimpulse JS discrepancy V/V |
| --- | ---: | ---: |
| 0 C | 1.080044e-9 | 1.136232e-9 |
| 0 L | 1.081118e-9 | 1.108245e-9 |
| 4 C | 7.105054e-10 | 1.018626e-9 |
| 4 L | 7.149138e-10 | 1.026266e-9 |

They remain refusals even though the absolute deviations are
numerically small. The next question is whether the direct-form
coefficient/recurrence rounding, the candidate realization,
or both contribute to this discrepancy. The unchanged JS
agreement gate cannot be waived by the native or nominal results.

## Oriented voltage sum

All 15 independent deck-level raw wire comparisons pass for both
stimuli, with raw delay retained. Across the full cohort the
worst original JS sum error is 6.282e-10 V/V and worst native
sum error 5.774e-8 V/V. Omitting the last oriented output
causes an error of at least 0.145746 V/V in the 30 negative
witnesses, refusing the derived aggregate allowance. These
checks do not promote the four individual JS refusals or prove
physical fidelity on hardware.

Fifteen focused tests passed. Reproduce:
```sh
python -m scripts.check_native_adaptive_rate \
  --prior /path/to/exact-checkpoint-100-report.json \
  --plan-out /path/to/plan.json > /path/to/report.json
```
The stable product export, default rates, supported solver and
release are unchanged.

Both entire actual experiments and their prospective plans were
byte-identical. Report SHA256
`50e26b1964a2b3943df30fafeaa973d88cb18c706e17dca267bf0d1579eb7170`
(394795 bytes).
