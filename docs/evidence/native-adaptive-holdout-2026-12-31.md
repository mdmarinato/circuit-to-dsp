# Out-of-sample common-rate holdout

The [preregistered holdout](native-adaptive-holdout-preregister-2026-12-31.md)
contains 13 independent decks and 35 oriented outputs, not the
nominal-plus-tolerance population used in the earlier shared
reference and ABI work. All 280 causal output predictions are
evaluated against the independent ngspice/impedance baseline
before compiling any selected common pair. The internal-rate
baseline repeats exactly for all 13 networks. The frozen
prospective plan hashes to
`635f6b955d7c590a07caca2de77475c590f7c9c4fc905ffb4e7474c42bf67ab6`;
131 of 280 output/rate/mapping predictions meet the nominal
target. All 13 decks have a predicted common candidate.

| Deck group | Frozen common rate/mapping |
| --- | --- |
| RC low, middle, slow tail | 192 kHz ordinary |
| RC high | 192 kHz prewarp |
| All 6 low/middle RLC | 384 kHz ordinary |
| RLC high broad | 192 kHz prewarp |
| RLC high moderate/narrow | 384 kHz prewarp |

The shared factor sum is 236 versus 166 for separate scalar
minima. These are structural estimates, not measured CPU use.
No pair is reselected after measurement.

## Measured and blocked outcomes

| Frozen denominator | Old full gate | Alternative per-output gate | Measured or blocked |
| --- | ---: | ---: | --- |
| 35 outputs | 20/35 | 25/35 | 30 measured, 5 blocked |
| 13 complete decks | 6/13 | 7/13 | 11 measured, 2 incomplete |

The RC slow-tail deck (two outputs) and low-resonance narrow RLC
(three outputs) are blocked by the exact original physical-state
pole margin. They are explicit model-guard refusals; the
prospective nominal selector did not select a different rate
after encountering the guard. The low-resonance moderate RLC
(three measured outputs) misses the finite 8192-sample tail
limit, among other implementation gates: native final-tail
peaks 1.590e-10, 4.363e-11 and 1.694e-10 V/V, exceeding 1e-12.
A longer separate diagnostic may explain this but cannot promote
the originally blocked/refused rows.

Among the 30 measured outputs:
- all 30 pass separate nominal target and state controls;
- 25 pass native frequency/tail, 28 native waveform and 22 original
  JS reference gates;
- low-resonance broad RLC and middle-resonance narrow RLC recover
  five previously refused outputs under the independent alternative
  per-output comparison, without erasing the old status;
- high-resonance moderate and narrow RLC inductor observations
  still miss the native relative frequency gate despite meeting
  nominal and waveform limits: worst gain errors 0.0021063 and
  0.0023231 dB, respectively (limit 0.001 dB).

The independent physical JS and Decimal references have maximum
absolute discrepancy 6.192e-11 V/V, candidate-JS vs stable reference
6.192e-11 V/V, and native vs stable reference 9.763e-8 V/V;
70/90-digit Decimal results agree exactly after specified rounding.
The worst native-vs-original/candidate absolute error nevertheless
reaches 4.592e-7 V/V (the original gate is retained), and worst
native relative frequency errors are 0.002324 dB and 0.013664 degree.
The measured alternative per-output gates retain the original
native checks and separate spectral/tail/state/nominal conditions;
there is no hidden relaxation.

## Oriented sums

All eleven completely measured networks pass the independent
S-reference raw oriented sum and both omission/resistance
perturbation negatives on both stimuli. Max S sum error
3.748e-16 V/V; smallest resistance-mutation sum error 3.270e-5 V/V.
Native raw sum comparisons pass in all eleven. The original
direct-JS sum fails in both low-resonance broad and moderate
RLC (up to 4.691e-7 V/V in the moderate network, against
3e-9 V/V); these original aggregate refusals remain visible.
The strict alternative deck gate in this experiment retains
the original aggregate as well as S and native sums, so
the low-broad deck has three alternative-qualified outputs
but is not counted as an alternative-qualified deck.
A separately prospective reference-contract study would be
needed to compare an S/native-only aggregate contract, not a
retrospective adjustment of this report.

The full intended 35-output cohort is **incomplete**, with
five deliberate unchanged guard blocks and additional measured
refusals. Next distinguish finite-capture tail from coefficient
pole margin and quantify the high-resonance inductor spectral
rounding residual independently. No adaptive runtime, production
export, release or physical/DAW qualification is implied.

Twelve focused unit tests passed. Reproduce with
`python -m scripts.check_native_adaptive_holdout --plan-out plan.json`
and preserve stdout even when the script exits nonzero for
the incomplete cohort.

Both complete experiments and the prospective plans were
byte-identical, including the incomplete disposition and the
five model-guard refusals. Report SHA256
`14db790de14acaf48e529c8ff0d331f9242354ee1cee833e9d32fffe41034f8b`
(399809 bytes).
