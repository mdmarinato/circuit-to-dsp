# Native binary32 polyphase host: qualification remains partial

[Preregistered native gate](native-polyphase-host-preregister-2026-12-31.md)
· [JS polyphase oracle](polyphase-host-fidelity-2026-12-31.md)

The actual Vult C++ kernel was compiled separately at every declared
internal rate and run in a streaming C++17 host using binary32 FIR
taps, binary32 sequential sums, circular state, and FMA contraction
disabled. This is not an installed plugin or DAW. Reproduce with
`python -m scripts.check_native_polyphase_host`.

## Measured population and refusals

All fifteen frozen selections executed both stimuli, real compiled
JS oracle and native host. All JS implementations retained the
established frequency and tail criterion. Native qualification uses
the previously published absolute waveform limit **1e-7 V/V** for
both stimuli and implementation limits 0.001 dB, 0.01 degree, and
final raw 256 samples at most 1e-12 V/V. Five native attempts qualify
and ten refuse; every refusal remains visible and no product profile
is admitted.

| Population | JS implementation | Native implementation | Native waveform | Full native qualification |
| --- | ---: | ---: | ---: | ---: |
| 15 selections | 15/15 | 12/15 | 5/15 | 5/15 |

All ten refusals miss the waveform gate. Three also fail the
frequency implementation gate: higher-Q RLC resistor at 384 kHz
ordinary (0.019572 degree); higher-Q RLC inductor at 192 kHz prewarp
(0.972681 dB / 0.038606 degree) and 96 kHz prewarp
(0.856722 dB / 0.221356 degree). These inductor measurements include
low-amplitude frequencies, so the relative gain criterion and absolute
waveform criterion are independently useful.

The five native-qualified selections are RC capacitor 48/96 kHz
ordinary, RC resistor 48 kHz ordinary, moderate RLC capacitor 48 kHz
ordinary and higher-Q RLC resistor 48 kHz ordinary. Only the RC
resistor at 48 kHz ordinary also meets the **separate** nominal
frequency research target across the sampled band. Passing a native
implementation test does not resolve bilinear warping.

Worst measured native-vs-JS nonimpulse error was 1.399e-6 V/V.
Nearest binary32 representation of the JS trace never exceeded the
waveform limit: maximum floor 2.967e-8 V/V for impulse,
1.443e-8 V/V for nonimpulse (zero samples above the threshold, versus
5330 actual native samples above it). Thus the recorded failures are
not forced by the final output representation floor alone; input,
recurrence, FIR and accumulation errors still need separate
attribution.

## Wire, delay and state

All 3/3 native wire witnesses retained the 64-base-sample delay,
passband magnitude error ≤0.000514 dB and phase error ≤1.18e-13
degree after declared alignment. But the factor-8 native wire raw
difference from the JS oracle was 5.731e-7 V/V. This is a useful
separately recorded clue that FIR arithmetic can matter; the wire
test does not authorize a relaxed waveform gate.

All three native 50-block state witnesses were bit-identical to a
whole stream and a fresh reset. Deliberately resetting the kernel
and FIR history at each block changed the result by 0.05808–0.12925
V/V. No sample count was lost. The method does not requalify native
aliasing from the JavaScript evidence.

The next experiment isolates the FIR tap/accumulator precision from
the actual native kernel and its rounded input, using the direct
host trace as a control. Do not promote a compensated alternative
until the original fixed fifteen selections have been replayed with
all refusals accounted for.

Two full native runs were byte-identical (47871-byte JSON; SHA-256
`7fedfc1cc969870b2785e195e091c32036773f441ef25cc4456d78cb9520ddd6`).
Twenty focused tests (four new native tests and sixteen prior
rate/host/polyphase tests) passed including an actual native wire,
state and a refusal-preserving native comparison. No product,
default, plugin ABI, DAW or physical circuit was changed.
