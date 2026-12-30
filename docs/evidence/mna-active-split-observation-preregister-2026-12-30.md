# Preregistered active split-observation diagnostic

Base: e1b04bb06534c6e23c5e29376c4fac42cad23393.

The [ordered active impulse](mna-active-ordered-pair-2026-12-30.md)
and [nonimpulse](mna-active-nonimpulse-2026-12-30.md) studies found
remaining scalar-native waveform refusals at the nearest binary32
output floor. Test whether their internal ordered observation pair
retains additional numerical information, not whether a normal
single-float audio output can exceed its format.

Freeze the seven existing graph observations below with their
original circuits and coefficients. Reuse the original 8192-sample
unit impulse and 4096-sample dyadic step/seeded noise. The original
native waveform outcomes are fixed for these observations:

| Fixture / probe | Impulse scalar | Nonimpulse scalar |
| --- | --- | --- |
| finite_follower / raw node | refused | refused |
| finite_inverting / raw node | refused | refused |
| finite_inverting / Eraw current | refused | passed |
| finite_inverting_holdout / raw node | refused | refused |
| finite_inverting_holdout / Eraw current | refused | passed |
| finite_follower_holdout / raw node | passed | passed |
| finite_follower_holdout / Eraw current | passed | passed |

Generate the ordinary ordered scalar source unchanged. Derive two
diagnostic-only variants by selecting the high or low word of its
existing final observation pair in the return statement, and do
not change numerical state updates. Compile and execute each with
the existing pinned native harness, in separate zero-state contexts,
for the same input. Also run the original scalar JavaScript and
native observations. Preserve source, input, compiled and trace
hashes.

Reconstruct each pair as a binary64 sum outside the native DSP.
Record whether rounding the reconstruction to binary32 returns
the entire original scalar-native trace exactly. Check reconstructed
waveform difference from the ordered scalar JavaScript against
the existing 1e-7 V/V or 1e-9 A/V native waveform limit, and retain
a separate independent full-MNA time reference for each input
with its original residual and physical-unit comparison bounds.
Apply the same finite and terminal guards. A discrepancy in
scalar classification or scalar round-trip is a diagnostic failure,
not permission to change the original result. Negative control:
negate only the low word and record whether the waveform criterion
detects the change at the previously refused probes.

No alternative high/low output is admitted to Studio, the CLI
or the audio product; the reconstruction is a software witness
in a different observation format. The original scalar refusals,
all numerical thresholds and product scope remain unchanged.
