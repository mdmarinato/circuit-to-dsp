# Wider exact-bit output policy

The [preregistered wider policy](native-bits-policy-preregister-2026-12-31.md)
evaluated 28 frozen decks and 75 oriented observations: 40 development
and 35 holdout. Both strategies retain the five original pole-guard
blocks (two whole decks); 70 observations were actually measured.
All 70 baseline and 26 distinct capacitor alternative builds completed.
The unchanged R/L baseline traces are shared between the strategies
rather than counted as a separate execution. The 96 impulse and 96
nonimpulse captures plus eight distinct extended captures total 200
actual scalar bit/decimal/pre-output and replay witnesses. All 200
one-bit corruption controls are detected, and all 18 overlapping
witnesses from checkpoint 141 are exact.

| Cohort | Historical alternative | Exact-bit baseline | Exact-bit Nyq1 on C / baseline on R,L |
| --- | ---: | ---: | ---: |
| Development observations | 40/40 | 40/40 | 40/40 |
| Development decks | 15/15 | 15/15 | 15/15 |
| Holdout observations, original horizon | 25/35 | 27/35 | 27/35 |
| Holdout decks, original horizon | 7/13 | 10/13 | 10/13 |
| Extended holdout impulses, separate | 5/6 | 5/6 | 6/6 |
| Extended holdout decks, separate | 1/2 | 1/2 | 2/2 |

Historical qualification and conservation are not overwritten. The
new deck diagnostic assesses independently stable and candidate JS plus
native exact-bit conservation, rather than requiring the inaccurate
original direct-form JS sum to pass. All 26 measured native, stable and
candidate deck sums pass on both stimuli with the same bounds; all
extended deck sums also pass. Maximum native conservation errors are
0.334 and 0.375 of allowance for baseline and policy respectively.

Every original-horizon positive in the baseline remains positive
under the fixed policy. The two high-frequency inductor gain refusals
are recovered by exact-bit transport, not by changing their scalar
sequences. The three low moderate RLC observations remain refused
at the original horizon (the unresolved tail is not treated as zero).
The extended low moderate capacitor now passes with Nyq1, yielding
six separately qualified extended impulses with both extended deck
sums. These results do not alter the historical five pole blocks or
the original short-horizon decisions. The extended stable reference
has the exact previous prefix and the previously measured extended
frequency/tail witness; its longer Decimal recurrence is not a new
measurement in this round.

Across all actual captures, the worst peak native difference against
candidate or stable JS is 9.768e-8 V/V (limit 1e-7). Among accepted
original or extended impulses, the maximum gain/phase errors are
0.000941591 dB / 0.003015468 degrees for baseline and
0.000741577 dB / 0.002767337 degrees for the fixed policy. The
existing 0.001 dB / 0.01 degree, waveform, nominal, tail and guard
limits remain unchanged.

The policy was chosen on earlier observations before this wider
replay, not validated on a genuinely untouched population. It
remains diagnostic-only. Next test actual shared-state tuple execution
with exact per-lane bit/pre-output/decimal witnesses and the same
policy, retaining all scalar dispositions. A plugin wrapper and novel
holdouts remain separate qualifications.

Two complete actual reports were byte-identical (1132320 bytes), SHA256
`7f1ee06e9a161722528bfb7a0a9875503a934aea39eebb08c370518b98b1f115`.
13 focused tests passed (five new policy, five bit capture and three
output-filter tests). Reproduce:

```sh
python -m scripts.check_native_bits_policy \
  --development /path/to/exact-checkpoint-122-report.json \
  --reference /path/to/exact-checkpoint-127-report.json \
  --old /path/to/exact-checkpoint-133-report.json \
  --tail /path/to/exact-checkpoint-135-report.json \
  --bits /path/to/exact-checkpoint-141-report.json
```
