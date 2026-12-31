# Preregistered native image/alias and sustained-signal checks

The joint scalar residual feedback realization in
[native residual feedback](native-quantization-feedback-2026-12-31.md)
qualified all 15 fixed impulse/nonimpulse selections. This does not
imply adequate image/alias rejection or acceptable behavior on a
sustained signal. The same actual Vult-generated native kernel,
binary32 scalar boundaries, widened FIR coefficients and accumulation,
64-base-sample causal delay at factors 2/4/8, and first-order residual
feedback are to be retained. No production setting is changed.

## Stage probes

Use the exact joint native host source as the base. Add only
instrumentation that records the rounded high-rate interpolator
outputs and permits an independent provided high-rate stream to enter
the decimator, through its existing phase loop, state, accumulation
and rounding implementation. Do not implement a second FIR oracle
inside the native probe. Check that ordinary processing of the
instrumented executable is byte-identical to the existing
uninstrumented native host, and compare the isolated stage traces
to the independent binary64 JS-host resampler implementation.

At factors 2, 4, and 8 repeat the complete existing image and alias
grid (33 interpolation images and 13 decimator aliases), with
identical cosine signals, sample counts, amplitude 1, settle
interval, amplitude estimator and -70 dB bound. Also measure
the actual full wire impulse, raw trace, peak delay (64 base
samples), passband magnitude and phase (0.02 dB / 0.1 degree).
Record all failures as such, not as successful incomplete
populations. Include factor one ordinary identity and independently
verify fresh state/block partition continuity. Preserve the old
analytic tap rejection check separately; a shaped nonlinear
finite-precision stream is not exactly its analytic tap response.

## Sustained actual-kernel checks

On all 15 frozen selections, run the actual joint native host and
the original direct-form compiled JS reference on a 0.1-second
coherent analysis window preceded by a 0.1-second settling window
(9600 base-rate samples total), using an exactly specified
four-tone sum at 20, 1000, 10000, and 20000 Hz, equal amplitudes
with total peak bound 0.8. Repeat at total peak bound 0.08.
Generate the stimuli once with the same base timeline for both
implementations. Compare absolute complete waveform against the
existing 1e-7 V/V bound and coherent relative complex transfer at
the four excited frequencies against the existing 0.001 dB and
0.01-degree limits; record windowed residual RMS separately.
Do not use a zero or near-zero denominator to silently pass a row.
The original nominal accuracy target is still separate. Use the
existing irregular native block partition on both amplitudes,
compare raw whole-stream and partitioned traces, repeat in fresh
state, and preserve the existing negative reset control.

This is a fixed diagnostic population (30 sustained-signal
attempts, 46 stage tones, 3 wire trials). If an existing impulse
qualification is not reproduced or a probe is missing, report a
blocked/incomplete measurement rather than assuming a pass.
Retain source/generated kernel/host and raw trace hashes, all
refusals and measured values. No wider product rating or actual
DAW admission follows from these bounded tests.
