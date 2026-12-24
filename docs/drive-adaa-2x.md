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
