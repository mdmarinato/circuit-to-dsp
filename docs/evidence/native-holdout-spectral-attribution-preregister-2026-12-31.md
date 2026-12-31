# Preregistered holdout spectral residual attribution

The [independent holdout](native-adaptive-holdout-2026-12-31.md)
retains high-resonance moderate and narrow RLC inductor
implementation-frequency refusals, and the [longer impulse
diagnostic](native-holdout-tail-2026-12-31.md) retains the low
moderate RLC capacitor relative-frequency refusal even after the
terminal tail settles. Attribute the error in the actual joint
residual-feedback implementation rather than loosening its
0.001 dB/0.01 degree threshold.

Freeze seven actual observation traces at their existing selected
rates/mappings:

| Source evidence | Observations | Base samples |
| --- | --- | ---: |
| Holdout 133, 384 kHz prewarp | High moderate L, high narrow L (refused); high moderate R, high narrow R (passing controls) | 8192 |
| Tail 135, 384 kHz ordinary | Low moderate C (refused); low moderate R, low broad C (passing controls) | 32768 |

Use exact previous report hashes; verify candidate JS J, native A
and stable JS S raw hashes and prior qualification dispositions.
Instrument the exact compiled Vult scalar and existing native
joint host solely to capture the binary64 pre-input interpolation
sum, actual rounded high-rate input, actual native rounded
high-rate observation, binary64 pre-output decimation sum and
actual base-rate scalar. Preserve all arithmetic, states,
delay and source coefficients. Independently replay the input
and output first-order residual roundings from the captured
pre-round values; require exact binary32 identities. Only this
diagnostic may capture up to 262144 high-rate frames for the
existing 32768-base-frame case; do not change product limits.

Layer the actual complex frequency residuals on the original
frequency grid and theory T, without re-alignment:

- J: candidate compiled JS on the original binary64 polyphase input.
- I0: same JS on the actual native binary64 pre-input FIR sum;
  binary64 polyphase decimation.
- I1: same JS on the captured native rounded high-rate input;
  binary64 polyphase decimation.
- K: captured actual native kernel output followed by independent
  binary64 polyphase decimation.
- D: captured binary64 pre-output native FIR sum.
- A: actual rounded base-rate native output.

Record J−T, I0−J, I1−I0, K−I1, D−K and A−D complex residuals,
closure against A−T, original relative errors, and each signed
complex contribution at the worst gain/phase points. Compare
independent long-double trigonometric DFT values at those
points. Also report nearest-binary32 Q of J and stable S as
separate diagnostics, not additive layers. Preserve all original
refusals and passing controls; quantify rather than assume
whether the representation floor alone accounts for them.

All seven rows and every tool failure are retained. Repeat the
full actual report. No change of rates, coefficients, numerical
thresholds, existing qualification or product/DAW admission
is implied by the attribution.
