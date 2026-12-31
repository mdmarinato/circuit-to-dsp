# Native joint residual feedback: stage and sustained-signal checks

[Preregistered population](native-spectral-dynamics-preregister-2026-12-31.md)
· [Prior joint native gate](native-quantization-feedback-2026-12-31.md)

The stage instrument records the rounded interpolator samples and
injects an independent high-rate stream into the existing decimator
phase loop. It does not replace that loop with a separate FIR.
For each factor, ordinary instrumented output was bit-identical
to the uninstrumented host, including wire impulse, irregular
partition and fresh-stream controls.

| Factor at base 48 kHz | Images passed | Worst image dB | Aliases passed | Worst alias dB | Wire gain error dB | Wire phase error degrees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 3/3 | -107.226 | 3/3 | -107.209 | 0.000502335 | 0.000000664 |
| 4 | 9/9 | -108.479 | 5/5 | -108.477 | 0.000513357 | 0.000000545 |
| 8 | 21/21 | -108.859 | 5/5 | -108.868 | 0.000515952 | 0.000001423 |

All 33 images and 13 aliases pass the existing -70 dB bound.
Each real wire has a peak delay of exactly 64 base samples and
passes 0.02 dB / 0.1 degree limits. The separate analytic stop
rejection is at least 92.348 dB (limit 80 dB). The isolated native
stage versus binary64 oracle peak difference is explicitly retained;
the worst is 1.3791e-7 at factor 4. The stage gate is spectral, not
the actual-kernel absolute waveform gate. This distinction avoids
calling the isolated stage sample-identical to the oracle.

All fifteen checkpoint 114 joint measurements were re-identified
using native source/compiler/harness identity and original native
and compiled JS impulse/nonimpulse trace hashes; none were lost or
substituted. This includes the four factor-one selections. The
coherent sustained multitone is the sum of cosines at 20, 1000,
10000, and 20000 Hz with each amplitude one quarter of the
declared total peak bound. The same 9600-sample base sequence,
including its 4800-sample settling interval, is used in both
original direct-form compiled JS and actual joint native host.

| Input peak bound | Qualified | Worst waveform V/V | Worst residual RMS V/V | Worst gain dB | Worst phase degrees |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.8 | 15/15 | 7.373e-8 | 1.529e-8 | 0.000040779 | 0.000023091 |
| 0.08 | 15/15 | 6.793e-9 | 1.606e-9 | 0.000043801 | 0.000025288 |

The unchanged absolute waveform limit is 1e-7 V/V and the
relative implementation limits are 0.001 dB and 0.01 degree.
All 30 partition and fresh runs were bit-identical to whole-stream
output. Intentional resets at irregular block boundaries caused
at least 0.00590766 V/V change. No zero/near-zero coherent
reference was silently accepted. All 30 selections and both
declared amplitudes are retained.

This does not establish a universal peak-error or noise guarantee,
real-time allocation/throughput, latency callbacks, plugin state
transport, or actual DAW behavior. It leaves the separate nominal
accuracy qualification and supported profile unchanged. Next
measure a diagnostic native plugin realization with an explicit
internal-rate contract, real host block calls, reported latency,
and independent wrapper traces before considering admission.

Reproduce with
`python -m scripts.check_native_spectral_dynamics --prior <checkpoint-114-report.json>`.
Eleven focused tests passed (five new plus six prior).
Two complete actual runs produced byte-identical 59398-byte
JSON reports, SHA-256
`0f3f0ab67cffb6c949aaea1addfab20afe26d144113812c5c83f6cc66094038b`.
