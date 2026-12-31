# Causal oversampled host fidelity

[Preregistered population and controls](oversampled-host-fidelity-preregister-2026-12-31.md)
· [Internal-rate study](nominal-rate-fidelity-2026-12-31.md)

This is actual **offline 48 kHz input/output** resampling around a
compiled diagnostic Vult JavaScript kernel: zero insertion, fixed
causal FIR interpolation, recurrence at the declared internal rate,
fixed FIR decimation. It is not the shipped host or a released
oversampling profile. Reproduce with
`python -m scripts.check_oversampled_host_fidelity`.

## Complete base-rate observations

All eight nominal oriented component voltages, two mappings and four
factors, 64/64 actual compiled attempts, met the existing
implementation comparison limits against the independent multirate
image-sum transfer. The worst compiled-versus-theory difference
was 0.000344807 dB and 2.545e-7 degree, final raw 256-sample peak at
most 1.243e-73 V/V. Real ngspice nominal reference versus the
independent analog impedance divider had maximum normalized complex
error 0.001139 of the established allowance.

After removing **only** the declared resampler delay in the diagnostic
comparison, the results versus nominal analog were:

| Internal factor | Ordinary bilinear | Single-anchor prewarp |
| ---: | ---: | ---: |
| 1x | 1/8 | 1/8 |
| 2x | 1/8 | 2/8 |
| 4x | 4/8 | 6/8 |
| 8x | 8/8 | 8/8 |

Counts are the sampled 20–20000 Hz research target (0.5 dB maximum
and 1 degree maximum), not a new acceptance policy. The independent
raw responses and the delay-aligned measurements are both recorded.
At 4x the nominal ordinary RC low-pass maximum magnitude discrepancy
is 0.317813 dB; at 8x it is 0.077770 dB. The worst ordinary 8x
nominal observation is 0.166086 dB / 0.435888 degree across the
population. The worst prewarped 8x result is 0.155622 dB /
0.187650 degree. This reproduces the previous internal-rate
trend with actual base-rate interpolation/decimation.

## Delay and image/alias controls

All three resampler witnesses measured the declared wire impulse peak
at sample 64 (1.333 ms base-rate additional delay, not the kernel's
phase), symmetric unit-sum taps, and delay-aligned passband ripple
under 0.000516 dB. The maximum delay-aligned wire phase error
was 1.13e-13 degree on the finite grid.

| Factor | Taps per FIR | Minimum stop rejection (dB) | Worst measured image (dB rel.) | Worst folded tone (dB rel.) | Direct FIR multiply upper bound/base sample |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2x | 129 | 92.81 | −107.20 | −107.20 | 516 |
| 4x | 257 | 92.37 | −108.47 | −108.47 | 2056 |
| 8x | 513 | 92.35 | −108.86 | −108.86 | 8208 |

There were 33 interpolation image projections and 13 injected
high-rate folded-tone controls; all satisfy the preregistered limits.
Naive selection of every second sample of the 28 kHz negative
control aliases into 20 kHz at full amplitude; the filtered path
suppresses it. These are **linear** image and alias tests, not
nonlinear alias or noise certification. The direct multiplication
counts are intentionally an upper bound for the unoptimized
prototype and do not measure host processing time.

## Block/state witnesses and limitations

All three frozen state controls used 50 irregular blocks and the same
4096-sample dyadic waveform. Whole-block versus partitioned FIR
output and actual compiled JS host output were byte-identical;
fresh kernel initialization was deterministic. Resetting the kernel
at every block changed base-rate output by 0.13389, 0.12821 and
0.03300 V/V respectively. That negative control demonstrates that
the block comparison isn't insensitive to lost state.

Two full runs produced byte-identical 127183-byte reports
(SHA-256 `5f5a4acb2839df8b147efef320fefc3731c581bc473f9614a6bea2a86c79288b`).
Ten focused tests passed, including the anti-alias negative control,
real compiled path and state reset witness and prior internal-rate
regressions.

Next independently implement a streaming polyphase FIR realization,
preserve the same declared delay and raw traces within a preregistered
numerical allowance, and quantify actual operation reduction separately
from host time. Native binary32, nonlinear aliasing, CPU deadlines,
actual plugin host sample-rate/latency reporting and real DAW/hardware
validation remain outstanding. No product, ordinary CLI, release,
or supported rate was changed.
