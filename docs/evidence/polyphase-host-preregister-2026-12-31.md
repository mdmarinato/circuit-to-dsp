# Preregistered polyphase FIR host diagnostic

Base: `1e801021024c7fb639ca548b26cc6e22e643550e`.
The [direct FIR host study](oversampled-host-fidelity-2026-12-31.md)
measured a 64-sample causal delay, raw base-rate responses and linear
image/alias rejection. The direct realization requires up to
516/2056/8208 multiply operations per base sample for 2x/4x/8x.
Optimize only the FIR implementation, not taps, coefficients, rate,
delay, kernel, test grid or gate.

## Prospective implementation

For each L=2,4,8, split the previous exactly normalized 64L+1 taps
into phases h[p::L], p=0..L−1. Interpolation outputs the phase
convolutions against current and prior base samples, multiplied by L;
64 base samples of history suffice. Decimation computes only the
selected output phase: phase 0 uses the current frame and older
phase-0 samples, other phase r uses input phase L−r from one frame
earlier. Preserve the equivalent 64-frame high-rate history and
causal ordering. No future samples or whole-file buffering is allowed
in the streaming realization. The deterministic direct-convolution
multiply upper bound reduces from 2L(64L+1) to 2(64L+1) per base
sample, excluding kernel cost. This is an operation estimate, not
an audio deadline claim.

## Frozen comparisons

Use all eight nominal physical component voltage observations and
ordinary/prewarp modes at 2x,4x,8x (48 comparisons). Repeat the exact
8192-sample base impulse and actual compiled diagnostic kernel on
both the original direct and polyphase interpolation/decimation
paths. Compare the intermediate interpolated sequence, compiled
high-rate output, and raw 48 kHz output with absolute sample error
≤1e-12 V/V. Compare the raw phase and aligned nominal metrics,
retaining the implementation limits 0.001 dB/0.01 degree and
all pass/refusal classifications of the direct path. Require exact
source and compiler hashes and the same direct raw output hashes as
the recorded checkpoint 102 (when supplied its verified whole
report); record separate polyphase hashes, not bit-identical as a
requirement after changing floating-point operation order.

Reuse the three state witnesses (RC C factor4 ordinary, moderate
RLC C factor8 ordinary, higher-Q RLC R factor4 prewarped), original
4096-sample dyadic stimulus and repeating block sizes
(1,7,31,128,257). Compare direct whole stream, polyphase whole stream
and polyphase partitioned stream, preserve kernel state and require
fresh reset deterministic. A deliberate kernel reset at every
block must still differ by >1e-6 V/V. Include finite-prefix tests
showing future samples cannot change already emitted outputs.

Separately repeat the resampler wire, sampled stopband and measured
image/folded-tone controls from checkpoint 102 with the optimized
implementation. Preserve every prior target and the 64-sample delay.
Report FIR multiplication bounds and optional local processing
timing in a separate non-gating benchmark on the same seeded inputs,
not a deterministic receipt or real host CPU certification.

The existing direct implementation stays as the oracle. Preserve
all blocked/incomplete observations. A successful polyphase study
does not authorize a product profile or establish native float32,
nonlinear aliases, live DAW latency reporting, or hardware behavior.
