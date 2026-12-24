# Numeric Nyquist-neighborhood diagnostic for the owned drive

This laboratory check covers the existing static antiparallel Shockley C99
fixture at preview `72a6cb1`. It is not a hardware comparison or a quality
claim for arbitrary circuits. It neither renders an audio file nor changes
the product or existing low-frequency alias checks.

Run `python -m scripts.check_drive_nyquist_alias` with Python/NumPy,
libngspice and a C99 compiler. The generated C is compiled with strict flags.
The laboratory command prints JSON and exits 1 when a declared limit fails.

Three independent coherent probes use 512 frames at 48 kHz, input 1.3 V
peak and bins 137, 199, 233. The comparison uses the actual `drive_next`
and the `drive_transfer` no-ADAA control. The independent reference is a
linear lookup of the native-ngspice DC transfer, evaluated on a 32× or 64×
clock and ideally projected to host band by retaining the coherent FFT
bins below host Nyquist. Refinement tests time-grid resolution, not the
separately fixed 5 mV DC table interpolation. The nonlinear fixture is
odd-symmetric, so no natural harmonic above the fundamental belongs in
the host band for these probes. The folds of the 3rd, 5th, 7th and 9th
harmonics are distinct from each other, DC, Nyquist and the fundamental.
They are assessed as bins, not individually attributed if higher orders
fold to the same bin. All reference selected-bin floors are below −167 dBc;
the fundamental difference between the two reference rates is <4 × 10⁻⁹ dB.

Before the run, the limits were: >1 dB reduction in folded-bin energy
relative to each path's own fundamental; ≤12 dB fundamental loss versus
the reference; reference refinement ≤0.05 dB and projected selected-bin
floor <−100 dBc. No correction for amplitude or phase is applied.

| Probe | Relative alias reduction | Alias margin | Fundamental loss | Retention margin |
|---|---:|---:|---:|---:|
| 12.84375 kHz | 18.142 dB | +17.142 dB | 1.826 dB | +10.174 dB |
| 18.65625 kHz | 1.753 dB | +0.753 dB | 5.808 dB | +6.192 dB |
| 21.84375 kHz | −0.608 dB | −1.608 dB | 12.945 dB | −0.945 dB |

[The recorded receipt](evidence/drive-adaa-nyquist-72a6cb1.json) reports
`not_matched`: the highest probe fails both criteria. Absolute folded
energy can decrease while folded energy relative to the much smaller
fundamental gets worse. The reported result does not generalize to all
signals or say that ADAA fails to reduce aliases at the lower probes.
