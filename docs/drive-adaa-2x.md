# Offline 2× experiment for the owned ADAA drive

This experiment applies the unchanged C99 drive at 96 kHz around a fixed
pair of realizable FIR filters. It reuses the three previously tested coherent
48 kHz probes at 1.3 V peak; these are not holdouts. It does not render
audio, benchmark a callback, or change the Studio processor.

Run `python -m scripts.check_drive_adaa_2x` with Python/NumPy, libngspice
and a C99 compiler. The runner compares actual compiled C99 ADAA at 1× and
2× to the same untreated C99 at 48 kHz. Fundamental loss is measured against
the independent 64× native-ngspice DC lookup reference projected to host
band, as in the prior [Nyquist diagnostic](drive-adaa-nyquist.md). It does
not correct amplitude or phase before checking >1 dB relative folded-alias
reduction or ≤12 dB fundamental loss.

The two FIRs are identical and fixed: 255 taps, Kaiser β = 8.6, 24 kHz
cutoff, coefficients `0.5*sinc(0.5*(n−127))*kaiser(255,8.6)[n]`, normalized
to unit DC before use. Insert zeros at 96 kHz; filter with twice the
unit-sum coefficients for interpolation, then drive, filter with the
unit-sum coefficients and retain the even indices. The periodic convolution
is the steady state of the specified causal FIRs on these probes, including
their phase. It neither measures startup state nor uses an ideal
interpolator/decimator for the prototype. The coefficient digest is in the
[numeric receipt](evidence/drive-adaa-2x-abd79a4.json).

| Probe | 2× relative alias reduction vs raw | 2× absolute alias reduction vs raw | 2× fundamental loss | 1× fundamental loss |
|---|---:|---:|---:|---:|
| 12.84375 kHz | 44.213 dB | 44.591 dB | 0.377 dB | 1.826 dB |
| 18.65625 kHz | 28.146 dB | 28.996 dB | 0.850 dB | 5.808 dB |
| 21.84375 kHz | 20.216 dB | 21.440 dB | 1.224 dB | 12.945 dB |

The numeric result matches the predeclared criteria on these probes. At the
highest, 1× had 0.608 dB *worsening* relative to its attenuated
fundamental, although its absolute folded energy decreased. A single FIR
has measured image attenuation of 117.54, 103.01 and 93.44 dB at the three
respective interpolation image frequencies. Combined FIR group delay is
127 frames (2.646 ms at 48 kHz), separate from the ADAA interval. An
unoptimized direct implementation skipping inserted zeros would require
about 510 FIR products plus two ADAA evaluations per host frame; exploiting
halfband sparsity or coefficient symmetry could reduce FIR work. These are
operation counts and theoretical filter delay, not observed host timing.

This warrants a separately reviewed causal streaming prototype, not default
inclusion. It still needs startup/reset and block-boundary equivalence,
withheld numerical stimuli, passband testing, measured CPU and a decision
about the latency cost. No hardware equivalence was established.

## Causal C99 stream experiment

Run `python -m scripts.check_drive_adaa_2x_stream` to compile a local
causal wrapper around the same generated ADAA and exact FIR coefficients.
It changes no import, Studio or plugin path. Three periods of 512 frames
are warmed from zero before comparing the fourth period with the
periodic result at the identical sample indices. No adaptive alignment,
phase correction or tuning is done. The two FIRs retain the same
theoretical 127-frame group delay.

The predeclared steady-state limit was 2 nV; the worst observed
difference was 4.48 pV. The entire output, including startup, was
byte-identical between one-sample, 64-frame and irregular partitions.
Explicit reset makes a repeat byte-identical to the original and the
separately tested silent input exactly zero. The controls show why this
matters: skipping the warm-up changes the compared output by up to
0.602 V, and skipping reset leaves up to 0.603 V of previous state in
an otherwise silent probe. Both exceeded the declared 1 mV minimum for
the negative controls. See the [numeric receipt](evidence/drive-adaa-2x-stream-91cc4b2.json).

An optional `--time-local` prints separate diagnostics. One local run
used 128 warm-up and 512 measured Python-to-C calls of 64 frames each:
median 183.596 µs, observed maximum 376.407 µs. This is a wall-clock
diagnostic of a specific isolated laboratory run, not CPU headroom
qualification for a plugin, an audio callback or the browser. The default
reproducible receipt omits timing. The test verifies state continuity,
reset and numerical equivalence on existing probes, not hardware aliasing,
an external holdout, or rollout readiness.

## Predeclared new numeric probes

Run `python -m scripts.check_drive_adaa_2x_holdout`. The two new cases were
selected before measurement, without changing the C99 implementation,
FIR, spectral gates or warm-up. These are stimulus holdouts for the same
authored circuit, not independent circuit designs or hardware qualification.
The original three reused probes remain separate.

At 48 kHz / 512 frames, use bin 157 at 0.93 V peak and bin 249 at 1.6 V
peak. Compile the same causal stream, feed blocks of 64 samples after
reset, warm up three complete periods, and compare the fourth with no
alignment or gain correction. The comparator uses independent native
ngspice diode cards, with a 2.5 mV DC table projected from 64×; compare
also a 5 mV table at 64× and the fine table at 32× to separate the two
numerical refinements. The original limits (refinement ≤0.05 dB, projected
folded floor <−100 dBc, relative reduction >1 dB and fundamental loss
≤12 dB) apply without change. Compare against the no-ADAA single-rate
C99 and record absolute folded reduction separately.

| Probe | Relative reduction | Absolute reduction | Fundamental loss |
|---|---:|---:|---:|
| 14.71875 kHz, 0.93 V | 32.043 dB | 32.605 dB | 0.562 dB |
| 23.34375 kHz, 1.6 V | 17.510 dB | 19.154 dB | 1.643 dB |

Both matched. The largest reference change was 0.000020 dB (DC-table
refinement); the coarser clock moved the fundamental less than
3 × 10⁻⁹ dB. Projected reference folded floors were below −177 dBc.
See the [separate receipt](evidence/drive-adaa-2x-stimulus-holdout-2800907.json).
This check does not cover nonstationary material, perceived sound, other
circuits, runtime budgets, or measured physical distortion.

## Nonperiodic numerical edge stress

Run `python -m scripts.check_drive_adaa_2x_edges`. This separate test
uses 1,518 voltage samples at 48 kHz: 256 zeros, +0.90 V for 384 frames,
−0.65 V for 384, a 101-point ramp to +0.30 V, a +1.20 V burst for nine
frames, then 384 zeros. It tests cold-start, settling and overshoot rather
than steady coherent alias bins. Product and reference start from zero
history and are compared at the same sample indices with no adaptive
delay. The candidate source tree is the frozen
`d643b05a38e98faea884de0535953aeb59e2411a` (original proof commit
`eb92846598ab336cffd2e08599d0190295528f95`; restored local commit
`7e52d852bab9e218d2460423e4148dd1e3f9ddc2`).

The independent comparator uses direct linear causal FIR convolution,
the literal native-ngspice DC table and the exact antiderivative of its
piecewise-linear interpolation between adjacent high-rate inputs. The
5/2.5 mV DC table refinement moved the reference by at most 5.06 µV
(limit 10 µV). Compiled C99 differed by at most 1.69 µV over the entire
sequence (limit 20 µV).

| Step | Half-step crossing | Overshoot | 1% settling |
|---|---:|---:|---:|
| 0 → +0.90 V | 126.589 frames | 1.190% | 129 frames |
| +0.90 → −0.65 V | 126.755 frames | 6.241% | 135 frames |

Both met the predeclared 127 ±2-frame crossing, ≤18% overshoot and
<256-frame settling guards. The final tail after 256 zero frames is
exactly zero (limit 1 µV); reset and replay in irregular blocks are
byte-identical to 64-frame blocks. The [numeric receipt](evidence/drive-adaa-2x-nonperiodic-edges-eb928465.json)
covers these states and this bounded sequence only. It does not establish
audio quality, physical hardware behavior, performance budgets, or an
independent circuit implementation beyond the authored model.
