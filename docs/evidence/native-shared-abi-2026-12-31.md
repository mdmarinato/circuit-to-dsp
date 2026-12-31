# Raw shared mono-input multi-observation ABI

The [preregistered fan-out study](native-shared-abi-preregister-2026-12-31.md)
builds two owned diagnostic-only plugins from the exact
[shared-state Vult and native host](native-shared-observations-2026-12-31.md)
arithmetic, removing only the standalone global kernel-call
counter from the plugin wrapper. Each instance has its own
state. The frozen shared source and generated C++ identities
match the standalone; impulse/nonimpulse hashes reproduce
checkpoint 129 exactly.

The two actual pinned DPF modules have one mono input and
respectively two or three ordered voltage observations in
one output bus, not a stereo or surround effect. The raw
CLAP and VST3 hosts query the actual channel counts and
reported latency. At 48 kHz the shared recurrence reports
64 samples raw latency. At 44.1, 96 and 192 kHz host rates,
the first output copies the raw input, the remaining outputs
are zero and reported latency is zero. The sum is therefore
the input for the explicit diagnostic bypass. No real DAW
channel-routing behavior is inferred.

| Frozen module | CLAP | VST3 | Observation order |
| --- | ---: | ---: | --- |
| RC:0 192 kHz ordinary | 21/21 | 21/21 | C, R |
| Higher-Q RLC:0 384 kHz ordinary | 21/21 | 21/21 | C, R, L |
| Total | 42/42 | 42/42 | |

All 84 rows pass. The 60 supported-host-rate rows reproduce
the actual standalone binary32 traces bit-for-bit, including
the two coherent multitone sequences, and all 24 bypass rows
are exact. The 76 fresh, four cycle and four reset/reactivation
rows exercise disjoint buffers and aliasing only the first
output with the mono input, one-frame/fixed257/irregular
partitions and rate changes on the same instance. No output
is silently dropped.

The additional independent stable JS comparison on the actual
binary32 input has worst waveform error 4.136e-8 V/V;
worst implementation gain and phase errors are 0.000017810 dB
and 0.000137924 degrees. Impulse nominal and tail gates pass.
The limits remain unchanged (1e-7 V/V, 0.001 dB, 0.01 degree
implementation, 0.5 dB/1 degree nominal).

## Guard and host compatibility

Across the 84 rows in each full run, the validated Linux
glibc interposer logs 177,588 process callbacks and two
explicit CLAP resets, with zero invocations of the ten
monitored exported allocator interfaces and zero caller MXCSR
control changes. That is not a universal allocation, lock,
denormal-mode or real-time guarantee.

The generalized host preserves input/output counts separately.
Its complete compatibility replay of the previous 228
mono/stereo rows reproduces the [checkpoint 120 guarded
measurements](native-plugin-callback-resources-2026-12-31.md)
exactly by row, with the same effective guard controls, owned
binary receipts, latencies, raw hashes and callback counts.
Both the new fan-out and compatibility reports repeat
byte-for-byte:

- Fan-out report SHA256
  `48c18b13136276504b6c3207c49bb129250bf52e95594a0e6f624c5e22b104c7`
  (234842 bytes).
- Compatibility resource report SHA256
  `69ffe896e08e4d5d1e1dabbdbcd2933f1cc3989bb33a23a2920aac36744e076a`.
- Separate fan-out instrumented cost receipt SHA256
  `a81b3afe12b8419a3a2a712173a529643badf3632cd603f7933a809300ef3a59`.
  Short nonimpulse 257-frame mean callback costs vary with
  local scheduling (about 1.82–11.43 microseconds per base
  frame across the observed two modules and ABIs). This is
  not a maximum-deadline bound or production recommendation.

Seventeen focused tests passed. Reproduce:

```sh
python -m scripts.check_native_shared_plugin \
  --dpf /path/to/pinned/DPF --out /new/fanout-dir \
  --prior /path/to/exact-checkpoint-129-report.json --repeat
python -m scripts.check_native_callback_resources \
  --dpf /path/to/pinned/DPF --out /new/compat-dir \
  --prior /path/to/exact-checkpoint-118-report.json --repeat
```

No stable product export, default solver, physical qualification,
actual DAW session or release has been changed or admitted.
