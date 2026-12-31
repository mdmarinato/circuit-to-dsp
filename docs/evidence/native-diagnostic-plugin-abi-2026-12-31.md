# Native diagnostic CLAP/VST3 wrapper: raw ABI evidence

The [preregistered wrapper contract](native-plugin-wrapper-preregister-2026-12-31.md)
freezes four mono variants and a stereo 192 kHz higher-Q inductor.
This experiment builds those five diagnostic-only Linux modules in
both formats using the pinned DPF revision. The supported product
profile is unchanged. It extracts the exact existing shaped native
host before its standalone entry point (including the original FIR
rings and residual state), regenerates the same Vult kernel, and
uses the same source for each independent channel. The final
compiler flags disable fast math and contraction.

## Fixed population

Each actual ABI query checked one audio input and output port/bus,
the expected mono/stereo channel count, and reported latency before
and after rendering. Raw callback output is compared bit-for-bit
with the independent standalone native realization, on identical
binary32 input samples, or with the bypass input. No convenience
host latency compensation is used.

| Diagnostic variant | CLAP | VST3 | 48 kHz host latency (samples) |
| --- | ---: | ---: | ---: |
| RC capacitor 48 kHz ordinary, mono | 21/21 | 21/21 | 0 |
| Higher-Q RLC inductor 96 kHz prewarp, mono | 21/21 | 21/21 | 64 |
| Higher-Q RLC inductor 192 kHz prewarp, mono | 21/21 | 21/21 | 64 |
| Higher-Q RLC resistor 384 kHz ordinary, mono | 21/21 | 21/21 | 64 |
| Higher-Q RLC inductor 192 kHz prewarp, stereo | 30/30 | 30/30 | 64 |

All 228 rows pass: 114 per ABI. Of those, 168 exercise 48 kHz
processing, and 20 each exercise 44.1, 96 and 192 kHz host rates
with bit-exact bypass and reported latency zero. Ten same-instance
rate cycles exercise 48 kHz, all three bypass rates and return to
48 kHz, and ten reset/reactivation rows repeat the original
processed trace. The other 208 rows use fresh instances (including
an explicit repeated nonimpulse call). Inputs include the 8192-frame
impulse, 4096-frame nonimpulse and both preregistered 9600-frame
multitones, one-frame, fixed 257-frame and varying
1/7/31/257/512/19 partitions, with both in-place and disjoint
buffers. All stereo independent-input, swapped-lane and silent-lane
attempts passed; all twelve silent-lane rows have exact zero on the
silent lane.

All five standalone identities and the exact original and candidate
JS/native impulse and nonimpulse trace hashes reproduce the
[checkpoint 114 baseline](native-quantization-feedback-2026-12-31.md).
For raw output vs original compiled JS on the new binary32 input
sequences, worst absolute waveform discrepancy is 4.165e-8 V/V
(limit 1e-7); worst gain error 0.000042660 dB and worst phase error
0.000085600 degrees (limits 0.001 dB/0.01 degree). The impulse
frequency grid and tail limits and coherent multitone limits are
retained. All 108 channel-frequency evaluations passed.

## Reset and host integration controls

The first diagnostic wrapper had no DPF reset designation. Its
actual CLAP reset callback requested a host restart rather than
clearing DSP history. It was refused by the new reset-specific
control. The diagnostic-only fix exposes DPF's designated reset
trigger and clears the same per-channel state as activation; the
raw reset test now reproduces each trace without requesting a
restart. This does not change any stable plugin. The initial
VST3 host also returned null for an output parameter queue: the
pinned SDK emits a latency notification through that queue. The
raw host now supplies bounded real queues; the final report
rejects any SDK assertions or other unexpected stderr, rather
than treating a numeric result with a broken host as a pass.
Candidate JS and original JS compiler identities are distinct;
the final baseline check verifies each trace against its own
frozen hash and verifies the candidate compiler hash against
the candidate field.

## Evidence and local callback cost

Two full raw measurement runs on the same freshly built modules
are byte-identical, 256045 bytes, SHA256
`ad30cf903ab47cab617de88e92b14adf2ecfef04ffb93d8baa5dd9eca0bd4d46`.
The separate cost receipt SHA256 is
`f870afc6d80e4bbfd74250e10d5cbd2d5a4346095d2c9201239eaca98480a3d3`.
The report retains compiler, SDK, source, generated kernel,
wrapper, host and binary identities, and every attempt's input,
reference and actual trace hashes. No binary or measured report
is committed. Reproduce:

```sh
python -m scripts.check_native_diagnostic_plugin \
  --dpf /path/to/pinned/DPF --out /new/output-directory \
  --prior /path/to/exact-checkpoint-114-report.json --repeat
```

Host wall time measures actual process callbacks with monotonic
timer/dispatch overhead, not build or setup. On this local Linux
x86-64 environment (kernel 6.18.64, GCC 14.2.0), the observed
mean per frame on fresh nonimpulse 257-frame blocks ranged from
approximately 42 ns (factor one) to 4530 ns (factor eight);
the largest aggregate mean across all fresh 48 kHz stimuli and
partitions was 5437 ns, about 26.1% of the nominal 48 kHz
one-frame period. These are short local measurements, not a
worst-case deadline, allocation, load, device, or DAW claim.

Sixteen focused unit tests passed. No actual DAW, hardware,
production plugin, rate expansion or release is qualified by
this diagnostic-only experiment.
