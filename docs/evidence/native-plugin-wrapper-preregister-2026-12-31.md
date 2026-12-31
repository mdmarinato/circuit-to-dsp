# Preregistered diagnostic plugin wrapper and latency contract

The [native joint scalar residual feedback](native-quantization-feedback-2026-12-31.md)
and [spectral/dynamics check](native-spectral-dynamics-2026-12-31.md)
passed all their fixed implementation populations. Existing supported
native plugins also passed a [separate regression matrix](local-native-plugin-matrix-2026-12-31.md).
Neither proves the experimental realization works under real plugin ABI
callbacks. This is a diagnostic-only Linux experiment.

Freeze four mono variants from the existing joint-qualified population:
RC capacitor 48 kHz ordinary, higher-Q RLC inductor 96 kHz prewarp,
higher-Q RLC inductor 192 kHz prewarp, and higher-Q RLC resistor
384 kHz ordinary. Add a two-channel independent-state diagnostic of
the same 192 kHz inductor. Use the exact original Vult compiler,
generated C++ scalar boundaries, widened polyphase host source and
feedback state (no duplicate implementation), pinned DPF
4238e1c7f0351bbe488d79f0899c540543ac7583, no fast math or FMA
contraction, and uniquely marked diagnostic-only plugin identities.

The host audio rate is explicitly 48 kHz. Each instance owns its
state, including FIR rings and quantization residuals, for each
channel. For factor 1 the reported added latency is zero; for factors
2, 4 and 8 exactly 64 base-rate samples. At 44.1, 96 and 192 kHz
host rates, bypass bit-exactly and report zero added latency, rather
than silently using a kernel built for a different physical rate.
At activation/reset, initialize every state and update the latency
contract; do not allocate history or resources in the process callback.
No production export or default is changed.

Build actual CLAP and VST3 modules from these owned sources only.
Use raw local ABI hosts to query the audio port and channel counts,
latency extension (CLAP) and processor latency (VST3), and render
the complete impulse, existing nonimpulse and coherent multitone
traces. Compare raw output with the standalone native diagnostic at
the exact same rate/amplitude and initial conditions; require bit
identity for equal input samples on the same compiler, plus the
unchanged absolute and relative numerical gates against original
compiled JS. A convenience host may compensate latency; record such
a separate comparison, never use it to infer the raw callback output.
Check one-frame and irregular block partitions, reactivation and
fresh-instance reset, in-place vs disjoint audio, unsupported-rate
bypass and return to 48 kHz. For stereo, feed independent inputs,
a silent channel and swapped lanes, comparing against independent
mono references; no crosstalk or shared residual state.

Record actual source/generated kernel, SDK, compiler and binary
identities, sample lengths, raw trace hashes, reported latency,
refusals and failures. Retain every selected variant and both ABI
results (no choosing only passing outputs). Measure callback execution
cost separately, with a named machine/compiler/size and no universal
real-time guarantee. No release, actual DAW qualification, device
fidelity, rate expansion of the supported product or stable plugin
admission follows from this experiment.
