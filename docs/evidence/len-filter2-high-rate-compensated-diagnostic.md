# Filter2: separate high-rate compensated-state investigation

This investigation retains the original source, board, switch/bridge, short-settle,
DC/startup and physical refusals. It does not change the existing two fixed
low-pass reference descriptors or default Studio DSP.

## Diagnostic sequence

- CP424: same frozen training and two independent holdouts, higher direct
  digital-coordinate fit rates 768 kHz, 1.536 MHz, 3.072 MHz, 6.144 MHz:
  0/8/16/24 of 24 fixed channel/mode/resistance conditions admitted. These
  were mathematical fits, not compiled results. The 768 kHz refusal and
  earlier 8x population remain.
- CP425: ordinary SOS binary32 coefficient rounding admits only 2/0/0 of the
  8/16/24 mathematical populations at 1.536/3.072/6.144 MHz, despite
  stable poles. CP426 scaled delta state coefficients admit 8/16/16;
  the eight high-pass conditions still refuse. CP427 separate exact delta
  numerator coefficients admit 8/16/24 mathematically. No coefficients
  were removed or refitted on holdout.
- CP428 direct high-rate actual native selected LP/BP/HP state execution:
  all 12 active and 12 idle observations passed. CP429 actual compiled
  32x/64x/128x causal FIR wire checks match the independent impulse oracle
  within 6.89e-15 V, all at 64 base samples delay. CP430 combines the
  exact selected three kernels with actual causal FIR at 48 kHz; same 24
  observations passed absolute and wire-relative criteria.
- CP431 fresh low frequency holdout retained two failures: LP 90 Hz idle
  1.079e-8 V/unit versus 1e-8 limit; HP 40 Hz gain 0.001834 dB versus
  0.001 dB limit. CP432 direct-state comparison retains LP idle refusal
  and HP near-limit pass (0.000890 dB). CP433 isolated drives show exact
  zero absent-lane output; the LP spectral residue arises in the driven
  channel, not measured cross-input coupling. CP434 isolated 40 Hz HP tone
  passes; this demonstrates multitone sensitivity, not a complete cause.
- CP435 separate compensated state additions only: same coefficients, FIR,
  rate, settle, limits and previous failed stimuli. LP residue 4.11e-11
  V/unit and HP gain error 0.0000581 dB; all 24 verdicts pass. Original
  refusals retained. CP436 new disjoint 30/19990 and 100/18970 Hz holdout:
  12 active + 12 idle pass in both absolute and wire-relative criteria,
  worst absolute 0.0002741 dB and 0.0010793 degrees; identical repeat and
  exact compiled kernels.

The actual candidate is limited to one dual-patched condition per mode, nominal
±12 V, frequency resistance fraction 0.8, Q fraction 0.2, input gain fraction
0.25, explicit 1 kΩ source and 100 kΩ load. The actual 48 kHz native host uses
32x for LP, 64x for BP, 128x for HP and a fixed 3-second warm-up. No additional
control conditions, startup, original vendor whole-device behavior or
equivalence of real hardware have been qualified.

CP437 measures the same executable workload with compile time excluded, three
runs on one Linux machine, median process wall time for 3.1 s synthetic input:
0.664 s LP (~4.67x audio duration throughput), 1.316 s BP (~2.36x), 2.596 s HP
(~1.19x). The benchmark includes signal generation, actual causal processing
and spectral measurement; no callback deadline or audio-device test. HP has
little processing margin. These observations do **not** qualify real-time,
plugin, other CPU, browser or multi-instance use.

Key receipts:
[mathematical rate](../../database/source-revision-audits/len-filter2-high-rate-fit-424.json),
[ordinary precision](../../database/source-revision-audits/len-filter2-high-rate-precision-425.json),
[delta numerator](../../database/source-revision-audits/len-filter2-delta-numerator-427.json),
[causal original](../../database/source-revision-audits/len-filter2-high-rate-causal-430.json),
[retained fresh refusals](../../database/source-revision-audits/len-filter2-high-rate-causal-holdout-431.json),
[LP isolation](../../database/source-revision-audits/len-filter2-high-rate-lane-isolation-433.json),
[HP isolation](../../database/source-revision-audits/len-filter2-high-rate-hp-isolation-434.json),
[compensated repeat](../../database/source-revision-audits/len-filter2-high-rate-compensated-435.json),
[fresh compensated holdout](../../database/source-revision-audits/len-filter2-compensated-holdout-436.json),
[performance](../../database/source-revision-audits/len-filter2-compensated-performance-437.json).

## Further diagnostic: exact phase-major FIR interpolation

The separate candidate transposes interpolation coefficients by
phase into contiguous memory and precomputes multiplication by
the power-of-two factor, preserving the exact ordered accumulation,
original decimator taps, filter core, rates, settling and guards.
Actual native CP436 compensated spectral output, CP436 wire
spectral output and CP429 wire impulse trace match byte-for-byte
at all 32x/64x/128x factors; repeated candidate output also
matches. No performance or deadline claim from a concurrent
test run. This establishes exact replay for these historical
observations, not general signal equivalence, measured hardware
or realtime plugin qualification.

## Further diagnostic: disjoint raw phase-major sample-bit replay

Two fresh 4,096-frame passes per host exercise impulses, separate
lane PRBS, dual-lane PRBS, fixed/alternating small steps, silence
and resets without musical material. At all selected 32x/64x/128x
rates, raw double output words of original and phase-major
native hosts are exactly identical in both filter and wire
mode: 98,304 scalar bit comparisons. Reset bytes repeat
exactly, absent lane is exactly zero in the first interval,
and generated Vult core identities are unchanged. This is
stronger than spectral equality on these particular inputs,
not a proof for all inputs/controls/hardware or a callback
deadline qualification.

## Checkpoint 608: controlled paired phase-major throughput

[Diagnostic](../../scripts/check_len_filter2_phase_major_benchmark.py)
and [receipt](../../database/source-revision-audits/len-filter2-phase-major-benchmark-608.json)
compare original and phase-major hosts on the same 3.1 s
full synthetic workload with identical exact historical
spectral bytes checked on every run. Compile time excluded;
five paired runs alternate order on one Linux x86-64 machine.
Median wall seconds original→candidate: LP 0.60668→0.59394,
BP 1.28962→1.18185, HP 2.55470→2.41869. Speedups 1.0214×,
1.0912×, 1.0562× respectively. **All three refuse the
preregistered 1.10× improvement target**, despite modest
observed gains. HP observed 1.2817× audio-duration throughput,
not an audio callback or multi-instance guarantee. Preserve
the exact-bit verified diagnostic; do not promote it to a
realtime/default implementation.

## Checkpoint 611: contiguous two-lane histories, exact sample replay

[Diagnostic](../../scripts/check_len_filter2_interleaved_host.py)
and [receipt](../../database/source-revision-audits/len-filter2-interleaved-host-611.json)
transpose the duplicated circular input/output history buffers
to contiguous lane pairs, keeping the phase-major coefficients,
all accumulation order, exact generated filter core, decimator,
rates and latency. The original historical raw signal/wire
hashes from CP607 (98,304 scalar comparisons) and CP606
compensated signal/wire spectral hashes match exactly at all
32x/64x/128x modes. No timing or callback qualification yet;
the previous 1.10× performance target remains unchanged.

## Checkpoint 612: counterbalanced three-layout throughput

[Diagnostic](../../scripts/check_len_filter2_interleaved_benchmark.py)
and [receipt](../../database/source-revision-audits/len-filter2-interleaved-benchmark-612.json)
execute original, phase-major and interleaved layouts with all
six permutations of host order per selected mode. Each timed
output matches the frozen historical compensated spectral bytes.
Original/phase-major/interleaved median wall seconds:
LP 0.62239/0.60952/0.60970; BP 1.32144/1.24950/1.21100;
HP 2.67262/2.33135/2.35971. Against the same-run original,
HP meets 1.10× for both phase-major (1.1464×) and interleaved
(1.1326×), LP/BP do not. The prior CP608 three target refusals
remain unchanged; results are workload- and machine-specific.
The interleaved layout is not universally faster than phase-major.
No callback, multi-instance or physical equivalence qualification.

## Checkpoint 613: offline single-instance block deadlines

[Diagnostic](../../scripts/check_len_filter2_phase_major_block_timing.py)
and [receipt](../../database/source-revision-audits/len-filter2-phase-major-block-timing-613.json)
compare historical and phase-major hosts with preallocated
input/output buffers, 3 s warm-up and 49,152 fresh frames.
For each mode the 64/128/256/512-frame block partitions and
both layouts produce identical raw output hashes. Only the
processing loop is timed; no scheduling, DAW, device, or
paced callback is present. Of 4,320 blocks per layout,
79 historical and 60 phase-major exceed their nominal
48 kHz block duration. LP had zero missed durations in this
one run; BP and HP retain observed misses. This is positive
evidence of the exact partition-independent output for this
input, and negative evidence against claiming deadline-safe
execution. No default/realtime promotion.

## Checkpoint 614: separate x86 SSE2 lane-pair kernel

[Diagnostic](../../scripts/check_len_filter2_sse2_host.py)
and [receipt](../../database/source-revision-audits/len-filter2-sse2-host-614.json)
explicitly vectorize the two independent double lanes of the
interleaved FIR history. Each lane keeps the same coefficient,
ascending accumulation order, non-fused arithmetic and original
filter core. Actual native signal/wire raw hashes (98,304 scalar
comparisons) and historical spectral hashes match CP611 exactly
at 32x/64x/128x. This is an x86 SSE2-specific candidate
with an explicit compile-time refusal on unsupported targets.
No timing, cross-architecture, callback, default or physical
equivalence qualification yet.

## Checkpoint 615: counterbalanced SSE2 performance result

[Diagnostic](../../scripts/check_len_filter2_sse2_benchmark.py)
and [receipt](../../database/source-revision-audits/len-filter2-sse2-benchmark-615.json)
compare original, interleaved scalar and SSE2 with all six
order permutations and exact verified historical output bytes
on every timed run. Median wall seconds for original /
interleaved / SSE2: LP 0.64438/0.62963/0.61077;
BP 1.26471/1.20550/1.19504; HP 2.56411/2.38705/2.41185.
SSE2 speedups against the same-run historical host are
1.0550×, 1.0583×, 1.0631×. The target of 1.10× is refused
for every candidate in this run, including interleaved.
No previous result is overwritten; the earlier CP612 HP
success and CP613 missed-duration observations remain.
No portable or real-time candidate promotion; further
layout work alone has not established sufficient margin.
