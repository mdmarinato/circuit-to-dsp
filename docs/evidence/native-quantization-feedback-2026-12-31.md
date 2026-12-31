# Native scalar residual feedback: all frozen implementation gates pass

[Preregistered experiment](native-quantization-feedback-preregister-2026-12-31.md)
· [Prior spectral attribution](native-inductor-spectral-attribution-2026-12-31.md)

All fifteen ordered two-word physical-state baselines reproduced
the complete checkpoint 110 measurement objects exactly. The
four prospective variants (60 attempts) all executed actual Vult
JavaScript, native C++17 and the widened streaming host. No
qualification threshold, frequency grid, coefficient, selection,
latency alignment or stimulus changed.

| Boundary carrying residual | Native frequency | Native waveform | Full implementation | Separate nominal target |
| --- | ---: | ---: | ---: | ---: |
| None (baseline) | 13/15 | 15/15 | 13/15 | 8/15 |
| Interpolator input cast | 13/15 | 15/15 | 13/15 | 8/15 |
| Kernel scalar observation | 13/15 | 15/15 | 13/15 | 8/15 |
| Decimator output cast | 13/15 | 15/15 | 13/15 | 8/15 |
| All three | 15/15 | 15/15 | 15/15 | 8/15 |

The individual boundary interventions are insufficient. The two
higher-Q RLC inductor prewarped cases remain frequency refusals in
each single-boundary variant; importantly, some errors increase.
The joint realization recovers both without losing a previously
qualified selection. Max gain error (dB) across the original grid:

| Internal rate | Baseline | Input | Kernel | Output | All |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 kHz | 0.0410672 | 0.00625550 | 0.0271982 | 0.0265034 | 0.000151101 |
| 192 kHz | 0.00264707 | 0.0203287 | 0.0268708 | 0.00225027 | 0.000177955 |

The joint maximum across all selections is 0.000177956 dB and
0.000159513 degree (limits 0.001 dB / 0.01 degree). Worst joint
absolute native versus original JS differences: 3.809e-8 V/V
(impulse), 2.509e-8 V/V (nonimpulse), against the unchanged 1e-7
V/V gate. Worst candidate-versus-original JS difference is
1.659e-10 V/V (limit 1e-9 V/V). The largest native terminal tail
is 1.430e-43 V/V. The distinct nominal target still fails seven
of fifteen; this is not an analog accuracy admission.

The four factor-one selections preserve both native trace hashes
when only an input or output host cast is modified. All twelve
variant/partition witnesses reproduce whole-stream and fresh
initialization traces exactly, while intentional block resets
produce nonzero differences. The real generated observation
operations are tested, not just an algebraic approximation.

The residual feedback modifies rounding-error correlation; an
impulse qualification does not prove spectral image/alias
performance, bounded long-running noise, arbitrary signal
amplitudes or behavior in a plugin process callback. Next,
preregister native image/alias and steady-state dynamic checks,
then assess native plugin ABI, latency reporting and performance.
The supported/exported product profile and defaults remain unchanged.

Reproduce with
`python -m scripts.check_native_quantization_feedback --prior <checkpoint-110-report.json>`.
Two complete initial arithmetic runs were byte-identical (SHA-256
`b2b4ab13851c41edf426b0d8dabc3fc18c363643f93d2748a14ce73e4dfaac94`).
An initial report schema collision between the output label and the
output-only alternative was detected before publication. Alternatives
now have their own object, retaining all fifteen unique explicitly
named selections. A third full run matched the lossless relabeling
of both previous runs byte-for-byte (271161 bytes, SHA-256
`444492c1a4688fe5d5ad2f6e956f3c0226cdf95a4e003ec8d8c05691ccc9e0df`).
Fourteen focused tests passed (six new plus eight prior), including
a regression for the output identity and variant namespace.
