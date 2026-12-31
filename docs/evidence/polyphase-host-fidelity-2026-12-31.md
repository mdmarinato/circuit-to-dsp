# Streaming polyphase FIR preserves the causal host

[Preregistered population](polyphase-host-preregister-2026-12-31.md)
· [Direct causal reference](oversampled-host-fidelity-2026-12-31.md)

The prior diagnostic used a real compiled Vult JavaScript kernel inside
a 48 kHz input/output FIR path. This experiment optimizes only the
FIR implementation, using phase convolution for interpolator and
decimator, causal per-block histories and exactly the same taps,
kernel and declared delay. Reproduce with:

```sh
python -m scripts.check_oversampled_host_fidelity > previous.json
python -m scripts.check_polyphase_host_fidelity --prior previous.json
python -m scripts.check_polyphase_host_fidelity --benchmark
```

The first report must match the pinned checkpoint 102 SHA-256
`5f5a4acb2839df8b147efef320fefc3731c581bc473f9614a6bea2a86c79288b`;
the verifier rejects any other input rather than silently replacing
prior evidence.

## Equivalent measured behavior

All 48/48 oversampled compiled comparisons retain the exact direct
raw trace and source/compiler identities from checkpoint 102 and all
nominal target outcomes. No frozen observation was dropped. Direct
versus polyphase interpolated impulse and compiled high-rate
impulse arrays were identical; maximum 48 kHz raw output difference was
1.111e-16 V/V. Worst direct-versus-polyphase complex-response difference
was 1.251e-10 dB and 2.307e-10 degree. Both implementations met the
original mapped implementation and capture limits.

All 3/3 resampler witnesses retained the 64-base-sample delay,
passband and 92+ dB sampled stop rejection; every measured linear
image and folded tone met its prior threshold. All three block/state
witnesses agreed with the direct base trace within 9.715e-16 V/V,
and polyphase whole versus partitioned output was byte-identical.
Explicit fresh reset and negative kernel-reset controls remained
valid. Three prefix controls changed every later sample and
measured zero change in the already emitted interpolator and
decimator prefix.

## Resource effect

The two-phase-filter structural multiplication bounds per base
sample fall exactly by the factor (excluding the compiled kernel):

| Internal factor | Direct FIR bound | Polyphase bound | Reduction |
| ---: | ---: | ---: | ---: |
| 2x | 516 | 258 | 2x |
| 4x | 2056 | 514 | 4x |
| 8x | 8208 | 1026 | 8x |

A separate non-gating local NumPy timing used 32768 base samples
(eight repeats of the original dyadic stimulus), one warm-up and
seven repetitions for each interpolation and decimation. The
sum of their recorded medians was 2.70 ms direct versus 1.78 ms
polyphase (2x), 7.90 versus 3.42 ms (4x), and 42.29 versus 6.58 ms
(8x), approximately 6.4x faster for 8x in that local run. The
experiment excludes kernel, compilation, audio driver and host
scheduling, and ran alongside software checks; the timing is not a
real-time CPU guarantee.

Two complete runs were byte-identical (161722-byte JSON, SHA-256
`37e533097035bbadda67a5f6e23d7d7f797376028266dd5f81ff22b6c8e7e5a9`).
The unmodified default direct report also replayed byte-identically to
checkpoint 102 after parameterizing the witness helpers. The deterministic
report retains separate raw trace identities.
Six new focused tests plus the ten preceding rate and direct-host
tests passed. No ordinary exporter, default, product rate, physical
or host qualification changed. Next qualify an explicit native
float32 resampling/kernel implementation with its own numerical,
alias, state and latency evidence before a real plugin/DAW trial.
