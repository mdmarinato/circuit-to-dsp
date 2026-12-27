# One-node ideal switch oscillator, offline lab

This typed lab profile solves one finite-resistance, hysteretic ideal switch
circuit. It does not read SPICE or CAD. It produces only a numeric JSON receipt
and is not connected to Studio, audio, code generation or plugin export.

```sh
python -m circuit2vult.ideal_self_sensing_sw fixtures/ideal-self-sensing-sw/startup.txt
PYTHONPATH=tests:. python -m unittest test_ideal_self_sensing_sw
```

The profile declares an unloaded observation of `OUT` relative to `0`, a
fixed DC supply from `VDD` to `0`, a pull-up from `VDD` to `OUT`, a
capacitor from `OUT` to `0`, and an initially OFF switch across that capacitor.
The switch senses the same two contacts; there is no separate square output.
All numbers are decimal SI. Supply takes volts, pull-up takes ohms, capacitor
takes farads then initial volts, and switch takes RON, ROFF, VT, and VH in
that order. Extra elements, changed contacts, an external load and alternate
switch behavior are rejected.

For each switch state with resistance Rs, the RC sees equilibrium
VDD / (1 + Rp/Rs) and time constant C * Rp / (1 + Rp/Rs).
The switch closes at VT + VH and reopens at VT - VH. A cycle exists only
if the OFF equilibrium is above the close threshold and the ON equilibrium
is below the reopen threshold. Startup begins at the declared capacitor
voltage, which must be at least zero and lower than the close threshold.
The receipt distinguishes the first close/reopen from steady charge/discharge.
There is no switching delay, noise, parasitic effect, loading, or physical
hardware claim.

The authored fixture gives a first close near 1.146013 ms and a steady
frequency near 1277.399 Hz. An independently written ngspice deck in the
tests checks startup, steady period, charge/discharge, peaks and troughs;
a second capacitance exercises the same assertions. The ngspice comparison
uses maximum 50 ns transient steps. These are not external holdout passes.

An upstream example of this *family* is André Leite's
[Dune vignette, pinned BSD-3-Clause source](https://github.com/milkway/dune/blob/4e82d10fc7c3acaf8738d3b4e090d13074745a04/r/vignettes/defaults.Rmd#L57-L64).
Its original SPICE is not included or accepted by the typed lab solver.
The authored fixture uses different values and startup conditions. Native
external qualification remains open (Gate 8).

## Native report-only inspection

Hosted Studio can inspect an untouched short native SPICE file in this family.
Use the regular file picker or POST it with `Content-Type: text/plain` to
`/circuit-graph`. Studio offers a downloadable JSON receipt, not a circuit
replacement. The typed offline command above still only accepts the typed
profile, not native SPICE.

The narrow native grammar requires a plain first-line title, one DC voltage
source, one pull-up resistor, one capacitor with explicit `IC`, one SW with a
literal RON/ROFF/VT/VH model, one short `.tran <step> <stop> UIC` card, and
`.end`. The switch's power and control terminals must both span the capacitor.
An omitted switch hint is accepted only when the declared initial voltage is
strictly below the lower switching threshold, where OFF is unambiguous.
The receipt distinguishes this from a literal OFF hint. No directives are
executed; the reported transient arguments are source metadata, not proof
of a simulated waveform, solver convergence or the requested grid's accuracy.
Direct conversion, netlist projection, and analyze/export requests are refused.

The untouched Dune literal linked above has SHA-256
`a39f88eb62cd9e994acba310c56000217e0713633c7169535df76cd210271aef`
for the exact bytes between its R string quotes, without an appended newline.
The report-only path gives its analytical steady frequency as 1168.376 Hz.
Neither this report nor the authored offline fixture closes external
conversion qualification (Gate 8).

## Offline C99 numeric probe candidate

The separate command below reinspects the exact native SPICE bytes. It emits
C99 source to stdout, without running SPICE. It is not a Studio export route.

```sh
python -m circuit2vult.native_self_sensing_sw_c99 /path/to/strict-native.cir --sample-rate 48000
C2D_SW_NUMERIC_EVIDENCE=1 PYTHONPATH=tests:. python -m unittest test_native_self_sensing_sw_c99
```

The C99 API uses caller-owned `c2d_sw_state`, initialized by
`c2d_sw_reset`, and `c2d_sw_process` writes voltage and switch-state samples
into caller-owned arrays. The first sample is exactly the intended initial
condition; state persists across blocks. Representable threshold events use
the post-transition switch state. The closed form preserves time across
thresholds between samples; at most one period wrap is possible in each
sample. There is no dynamic allocation, event iteration or dependence on
block length. Identical block splits are checked on the same compiled build,
not promised bit-for-bit across different math libraries.

The only rates are 44.1, 48 and 96 kHz. The period must cover at least eight
samples, each dwell must be at least one thousandth of a sample, and startup
and period must be at most 60 s. Unsupported loads and ambiguous native
syntax still fail before emission. These checks are numerical guardrails:
this is raw ideal sampling without bandlimiting or oversampling. The
switch-state edge is discontinuous, the capacitor voltage has slope changes,
and a sufficiently short dwell may be invisible in the sampled state.
No claim of alias-free sound, measured device fidelity, real-time scheduling,
or plug-in qualification follows from this test. Gate 8 remains open.

For the two authored numerical cases (270 and 4400 ohm RON), the C99
pointwise maximum error against the independent analytic voltage was
1.44 pV across all three sample rates. Against the independently transcribed
ngspice deck (3 ns ceiling and explicit tolerances over the local transient),
maximum first-close difference was 2.60 ns, maximum individual period
difference 25.9 ns, and maximum continuous extremum difference 0.106 mV.
The maximum direct sampled-voltage difference was 18.4 mV in the faster
discharge case. The wider discharge case also verifies every observed
switch transition brackets its ngspice reference within one sample. That
sampled transition claim is intentionally not made for the narrow case.

## Offline alias experiment (not part of the C99 candidate)

The separate numerical experiment uses exact capacitor-voltage integrals
over each sampling aperture, then applies a unit-DC 513-tap Kaiser FIR at
8× before decimation. Voltages are in V, integrals in V·s. The nominal cutoff
is 0.40 times the output rate and the declared passband is at most 0.30 times
that rate. The symmetric FIR delay is 32 output samples (0.726, 0.667, and
0.333 ms at 44.1, 48, and 96 kHz). Timestamps refer to aperture centers.
An implementation that acquires samples in real time would also have to
account for the half-subinterval aperture support. This lab uses held initial
voltage for negative-time prehistory; it is not a physical startup model.
No switch-state waveform is filtered or qualified.

A [preregistered comparison](evidence/self-sensing-sw-band-preregister.json)
used a separate periodic closed-form voltage oracle with dense phase
sampling. It compared the filtered, sampled output against the contribution
from only below-Nyquist harmonics with the same aperture and FIR transfer.
This measures folded residual, normalized to reference fundamental RMS,
rather than treating attenuated treble as lower alias. Exact interval
averaging without the FIR and a high-cutoff filter of the same delay were
negative controls. Only steady voltage was scored for alias.

The [initial run](evidence/self-sensing-sw-band-initial.json) failed oracle
resolution (4,096 vs 32,768 phase points: up to 235.4 µV in-band coefficient
bound). Refining only the oracle to 32,768 vs 262,144 phase points brought
that bound below 4.02 µV without changing the DUT or the threshold.
The [refined result](evidence/self-sensing-sw-band-refined.json) passed all
nine case/rate combinations. In the original narrow-dwell Dune input,
the box average alone measured −23.37 to −30.35 dBc and the intentional
underfilter −17.03 to −24.22 dBc. The candidate measured −88.07 to −96.83 dBc
at the same rates, a 63.79 dB or larger improvement over interval averaging
alone. These are numerical residuals for these inputs, not hardware or
plug-in measurements.

With the independently obtained, hash-checked original Dune literal:

```sh
PYTHONPATH=. python scripts/check_self_sensing_sw_band.py --dune-literal /path/to/unaltered-dune-literal.cir
PYTHONPATH=tests:. python -m unittest test_native_self_sensing_sw_band
```

No production graph, C99 generator, live audio or plug-in path calls this
experiment. Before any product export, separately qualify bounded streaming
cost and memory, declared startup and actual latency, alias under control
changes, and independent circuit coverage. Gate 8 remains open.

## Offline causal C99 stream

A separate C99 candidate computes each aperture integral causally, maintains
fixed-size FIR history, and writes **capacitor voltage in V** into caller-owned
arrays. No product route calls it.

```sh
python -m circuit2vult.native_self_sensing_sw_stream /path/to/strict-native.cir --sample-rate 48000
PYTHONPATH=tests:. python -m unittest test_native_self_sensing_sw_stream
PYTHONPATH=. python scripts/check_self_sensing_sw_stream.py --dune-literal /path/to/unaltered-dune-literal.cir
```

Use the emitted `c2d_sw_stream_state`, call `c2d_sw_stream_reset`, then
`c2d_sw_stream_process`. Allocate the state outside processing; the observed
x86-64 layout is 8,232 bytes including duplicated ring storage for bounded
indexing. The immutable coefficients are not per instance. No per-block
heap allocation or variable-sized stack buffer is used. A length-zero call
performs no updates. Each output needs at most eight aperture integrals,
with at most three pieces in each, then one symmetric FIR sum.

Output index `n` represents aperture-center time `(n - 32)/rate`.
The latest contributing aperture closes at `(n + 1/16)/rate`;
availability therefore trails the represented center by **32.0625 output
samples**. This is the geometric window contract, not the measured
end-to-end time of a host. Reset establishes stated IC-held history before
physical time zero. The stream uses one input half-aperture for the first
subsample and never reads future modeled windows relative to its declared
availability time.

On the pinned original Dune literal, the three compiled configurations
matched the previous offline probe within 0.23 nV over 8,192 values at each
rate. Different block splits and repeated reset were byte-identical within
each compiled build. The off-by-one control differed by at least 2.75 V.
Additional authored narrow- and wide-dwell cases check reset and split
behavior in the test suite; the laboratory checks do not extrapolate to
arbitrary filters, loads, or physical startup.

The [indicative x86-64 host measurement](evidence/self-sensing-sw-stream.json)
timed 12,000 consecutive 64-frame calls per rate after 512 warmup calls, on
the normal host scheduler. Timings include the monotonic clock overhead
but exclude file I/O and setup. The hard application budget would be
64/rate seconds per block. Host observations were:

| Rate | Budget (µs) | p50 (µs) | p99 (µs) | p99.9 (µs) | Worst (µs) | Deadline misses |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 44,100 | 1451.2 | 20.4 | 64.8 | 236.1 | 2924.7 | 2 |
| 48,000 | 1333.3 | 20.4 | 72.9 | 196.5 | 483.1 | 0 |
| 96,000 | 666.7 | 20.4 | 60.1 | 229.5 | 1407.9 | 3 |

The wall-clock tail exceeded budget at two rates. A fast median does not
resolve that; this is not real-time qualification, or a claim about why a
particular block missed. Before public export, measure on defined target
hardware in the intended callback mode with multi-instance load, budget
for the host and I/O, and investigate the tail rather than discounting it.

### Paired thread-time follow-up

A separate [paired timing run](evidence/self-sensing-sw-stream-paired.json)
made three repeats of 12,000 calls at each rate on an AMD EPYC 9V74 x86-64
Linux host. Stable CPU base/max frequency was not exposed by the host.
The harness nested `CLOCK_THREAD_CPUTIME_ID` inside `CLOCK_MONOTONIC`
around each *unchanged* processing call (both clocks reported 1 ns
resolution). Timings include the cost of the applicable clock reads.
The evidence stores repeat-level and pooled statistics:

| Rate | Wall p99.9 / max (µs) | Thread CPU p99.9 / max (µs) | Wall-only misses | Both miss |
| ---: | ---: | ---: | ---: | ---: |
| 44,100 | 107.2 / 255.0 | 106.2 / 254.7 | 0 | 0 |
| 48,000 | 125.0 / 5740.5 | 117.0 / 2349.8 | 1 | 1 |
| 96,000 | 117.0 / 1626.4 | 116.8 / 1625.7 | 0 | 1 |

No CPU-only misses occurred. The wall-only event is consistent with time
not charged to the measured thread, but it does not identify its cause.
The two paired misses rule out attributing *all* the misses to off-thread
time under these clocks. Thread accounting can still include effects other
than arithmetic throughput; it does not determine the cause of the
CPU-accounted outliers. The release gate remains held. The paired harness
defaults to three repeats (`--repeats 3`) and never changes numerical gates
or the processing function.

### Clock-density differentiation at 96 kHz

In one further [controlled comparison](evidence/self-sensing-sw-clock-density.json),
two state instances of the same compiled kernel alternated measurement order
on consecutive 16-call groups. The same Dune voltage output compared
byte-for-byte, including warmup. One arm nested both clock reads around
every 64-frame call; the other nested one pair around the whole group.
The per-call arm sums measured call intervals (excluding between-call
bookkeeping); the group timer includes the dispatch loop. Six repeats
produced 4,500 groups per arm in one compiler profile and environment.

| Group timing arm | Wall median / p99.9 / max (µs) | CPU p99.9 / max (µs) |
| --- | ---: | ---: |
| Sum of individual intervals | 339.9 / 1187.8 / 5782.1 | 952.1 / 1319.5 |
| One interval per group | 336.3 / 1862.3 / 4421.2 | 1715.3 / 2498.2 |

Long tails were observed even with the lower clock density. This does not
identify why the tails occurred or establish a statistically significant
difference between arms. Individual timing observed four wall and two CPU
misses against the 666.7 µs per-call budget. In the batch arm, the 24
wall-clock groups that reached that budget do not reveal which individual
calls, if any, missed; no group exceeded its 10,666.7 µs combined budget.
The product export decision remains held.

```sh
PYTHONPATH=. python scripts/check_self_sensing_sw_clock_density.py --dune-literal /path/to/unaltered-dune-literal.cir
```

### Optional interior recurrence (isolated comparison)

An optional numerical C99 variant precomputes the fixed full-aperture
decay and its integral for each phase. For a full aperture strictly inside
one phase it multiplies the voltage offset from equilibrium by the fixed
decay and integrates it with the fixed weight. Threshold and partial
apertures still use the exact original exponential integral. The offset is
re-anchored from exact phase time at boundaries, after a partial aperture,
and after at most 256 full interior updates. Phase timing and FIR history
indexing are unchanged. This entry point does not replace the original
emitter (the default emitted C for the exact Dune bytes remained
byte-identical at all three rates), and nothing in Studio invokes it.

The [frozen acceptance criteria](evidence/self-sensing-sw-recurrence-preregister.json)
allow a 2 nV variant-to-baseline delta, a 20 nV variant-to-offline delta,
and require at least 10% lower median thread CPU time at each rate. The
[matched Dune comparison](evidence/self-sensing-sw-recurrence.json)
alternated 750 warmed groups of 16 calls to each implementation (64 frames
per call), compiled in the same `-O2` translation unit. Output voltages
remained within 65 fV of baseline at every rate, and phase, elapsed time
and history index agreed at every group boundary.

| Rate | Original / variant group CPU median (µs) | Median CPU reduction |
| ---: | ---: | ---: |
| 44,100 | 328.82 / 246.06 | 25.17% |
| 48,000 | 335.78 / 245.53 | 26.88% |
| 96,000 | 336.19 / 245.38 | 27.01% |

State grew from 8,232 to 8,248 bytes on this host; no heap was introduced.
Tests also compare against the previous offline probe on authored narrow,
wide, sub-aperture, and slower re-anchor cases, including reset, split blocks,
and refusal paths. These lower typical compute costs are an offline
observation, not a deadline proof. The earlier per-call deadline evidence
still applies to the unqualified product envelope; the batched comparison
does not resolve individual latency tails. Keep product export held.

```sh
PYTHONPATH=tests:. python -m unittest test_self_sensing_stream_recurrence
PYTHONPATH=. python scripts/check_self_sensing_sw_recurrence.py --dune-literal /path/to/unaltered-dune-literal.cir
```

### Long-phase accuracy regression

A separately authored 96 kHz fixture puts its first close just before or
after a 64-frame boundary near 60 s, then uses another pair of decks to
bracket reopening after two steady cycles near 120 s. The independent
50-digit Decimal reference places those four events at offsets of
−0.200, +0.281, −0.266 and +0.318 ns from their respective boundaries.
The former raw C99 implementation reported CLOSED one sample early in the
+0.281 ns startup case. The exact and recurrence streaming probes also
deviated by about 167 nV from independently integrated capacitor voltage
and the declared FIR near that edge, above the existing 20 nV oracle gate.

All three C99 numeric modes now carry a compensated elapsed phase. Event
comparisons use the corrected remainder; phase resets preserve the
sub-aperture residual, and FIR processing/availability is unchanged.
The long raw regression compares 64-frame groups against 17+0+47 splits
through the full run and checks switch state on both sides of each edge.
Both streaming variants are checked against the independent Decimal
voltage integral in the startup window. On the test host their maximum
window errors were below 55 fV. Raw phase/correction and the streaming
state are caller-owned; the revised streaming layout adds one double
relative to the historical sizes above. Compile without floating-point
reassociation (for example, without `-ffast-math`).

This only repairs long-run numeric phase and voltage. Earlier timing
reports remain historical; no real-time tail was retested or qualified,
and no app or export decision changes.

```sh
PYTHONPATH=tests:. python -m unittest test_native_self_sensing_sw_longrun
```
