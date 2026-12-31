# Preregistered oversampled base-rate host diagnostic

Base: `7bcb27553455d91bc06e908cab6c057d6067b566`. The
[internal-rate study](nominal-rate-fidelity-2026-12-31.md) measured
transfer functions at four internal rates but did not resample audio.
This follow-up measures a causal 48 kHz input/output path with explicit
interpolation, a compiled diagnostic Vult recurrence and decimation.
It remains offline software evidence, not a released host or default.

## Frozen experiment

Reuse the three nominal networks (RC, moderate RLC, higher-Q RLC)
and all eight oriented component-voltage observations from the previous
study. For every observation evaluate ordinary and single-anchor
prewarped mappings at factors 1, 2, 4 and 8 (48/96/192/384 kHz):
64 actual compiled JavaScript attempts at the same frozen coefficients
and frequency grids. Factor 1 has no FIR or added delay. Retain every
failed/reference/compiled observation; do not choose only passing
examples. Measure nominal AC with fresh ngspice workers for the
three physical decks, including internal nodes; retain the original
complex reference allowance `2e-10 + 1e-8*abs(expected)`.

For factor L > 1 use one real symmetric causal Kaiser-windowed sinc
filter at internal rate 48000L, exactly 64L+1 taps, cutoff 24000 Hz,
beta 8.6, normalized to unit DC sum. Interpolation inserts L−1 zero
samples then applies the same taps multiplied by L. Decimation
applies the unit-sum taps then selects every Lth high-rate sample
starting at index zero. Both FIRs start at rest; truncate to the
defined capture rather than relying on future input. The combined
declared linear-phase resampler delay is 64 base-rate samples
(1.333 ms) for L>1. Do not include the filter kernel's intrinsic
phase as artificial delay. Keep measured raw response and align
only by the declared FIR delay for comparison. No default change.

Use an 8192-sample base impulse for every attempt. Evaluate raw
complex DFT at the previous nominal grid. Independently compute
the multirate transfer by summing all L image terms of the two FIR
transfers and the analytic digital kernel at
`(f + k*48000)/48000L`, k=0..L−1. The interpolation factor L
cancels the decimation 1/L. Require the previous compiled
implementation limits 0.001 dB and 0.01 degree versus that
multirate theory; final 256 raw samples peak ≤1e-12 V/V. Then
report aligned nominal-ngspice errors separately, retaining the
research target 0.5 dB/1 degree on 20–20000 Hz and the separately
observed 21600 Hz edge. A rate prediction does not authorize it.

## Independent resampler witnesses

For each factor 2/4/8, verify symmetric finite taps, unit DC, raw
wire impulse peak at exactly sample 64, wire passband 20–20000 Hz
within 0.02 dB and 0.1 degree after declared alignment. Evaluate
one-filter stopband 28000 Hz through that internal Nyquist on 1025
linearly spaced points: target at least 80 dB rejection. With actual
steady-state zero-insertion interpolation, generate separately
1, 10 and 20 kHz unit cosine tones and project the spectrum at all
in-range image frequencies `k*48000 ± f` (k positive, above
28000 through internal Nyquist, exclude Nyquist equality).
With actual decimation inject high-rate tones at 28, 35,
47 kHz (plus 76 and 95 kHz when below internal Nyquist). Project the
folded tone in the output. Require each image/folded alias magnitude
at most −70 dB relative to the fundamental/unit input.
Use 4800 base-rate steady samples preceded by 128 samples to
settle and exact integer-cycle bins. This is a measured **linear**
resampler check, not proof for nonlinear harmonic aliasing.

## State and resource checks

For nominal RC C factor 4 ordinary, moderate RLC C factor 8 ordinary,
and higher-Q RLC R factor 4 prewarp, use the existing 4096-sample
dyadic step/noise stimulus. Compare whole-block versus irregular
base blocks repeating (1, 7, 31, 128, 257) until exhausted, preserving
high-rate FIR memory and kernel state. Use the same actual compiled
Vult kernel in single and partitioned execution with a fresh state
for each comparison; a deliberate kernel reset at each block is
the negative control. Require FIR and final block difference ≤1e-12 V/V,
whole versus partitioned kernel identical with the same input,
fresh reset deterministic, and negative control difference >1e-6 V/V.
Report deterministic direct FIR multiplication upper bounds and
optional local wall timing separately; do not infer DAW deadlines or
native CPU capacity. Record exact taps, compiled source, raw trace
identities, delay and individual failures. No product resampler,
native float32, real DAW or hardware qualification follows automatically.
