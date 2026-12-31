# Preregistered spectral precision attribution of native residuals

Base: `e524267438a24dbecf626a4c4cc09e18b01327de`. The
[physical-state study](native-physical-state-precision-2026-12-31.md)
recovered 13/15 native qualifications. The ordered two-word form
recovers every time-domain waveform observation but both higher-Q
inductor prewarp frequency witnesses remain refused. A scalar
per-sample representation floor below 1e-7 V/V does not establish
a low-amplitude spectral error floor.

## Fixed observations

Use both compensated-delta and ordered-two-word forms at the two
remaining frequency refusals (higher-Q RLC L 96000 and 192000 Hz
prewarp), and two already-qualified positive controls (higher-Q
RLC R 192000 Hz ordinary and RC R 96000 Hz ordinary): eight
form/selection observations. Freeze the same physical values,
8192-base-sample impulse, original taps, widened-FIR host,
64-base-sample delay, actual code, compiled source identities,
frequency grid, and 0.001 dB / 0.01 degree implementation and
1e-7 V/V waveform limits. Do not fit any coefficient or select a
different stimulus after observing the error.

Require the exact checkpoint 110 report SHA-256
`ec001453aa2b66f26ebc80944db7bc9151a880486fef6f78cbd2eb2b51fb2025`
and reproduce the eight raw native / candidate JS impulse hashes.
Use actual compiled native and JS recurrence, not a simulated
rounding replacement.

## Independent layer projections

For the same base impulse, retain the following full traces:

- J: actual compiled candidate JS in the double FIR host.
- Q: nearest binary32 representation, independently rounded at
  every base-rate sample of J.
- R: actual compiled JS on the high-rate interpolation input
  rounded to binary32, double decimation followed by nearest
  binary32 base output.
- P: actual compiled C++ recurrence on that same rounded input,
  bypassing the FIRs inside the native executable, double decimation
  and nearest binary32 base output.
- A: actual complete widened-FIR native host. This is the only
  native host qualification trace.

Determine each layer's frequency errors versus the same independent
multirate theory. Record the worst gain and phase frequencies and
complex expected/measured responses at those frequencies. Examine
the exact telescoping residual contributions J−T, Q−J, R−Q,
P−R, A−P, where T is the independent theory. Require the DFT
of their sample-domain differences to reconstruct the actual
complex residual within 1e-12 + 1e-8*abs(residual). This telescoping
check is arithmetic decomposition, not an assertion of causal
independence. Compare the full P and A waveform identities.
In particular report whether Q alone meets the frequency gate,
without treating a final output representation as a universal lower
bound on every possible rounded recurrence waveform.

At the actual worst gain/phase points compare binary64 DFT to
a separately summed extended-precision DFT of A and Q when
long double is wider; report unavailability explicitly otherwise.
Retain raw trace SHA identities and observed error counts. No
coefficient, profile, capture, measurement threshold or product
acceptance change in this diagnostic. Subsequent alternative
inductor observation must be preregistered separately.
