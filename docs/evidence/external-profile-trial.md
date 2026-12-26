# External synth, compressor and effect trial

This is a local test of the RC.3 evolution tree
`eeb4e36d8b1d5bc08e3787d278e3b5ef0869de26`, not a new release. The purpose is
to distinguish external files that convert without editing from the internal
controls and from honest refusals. No third-party assets are redistributed.

## Effect: one new independent pass

The unchanged MIT-licensed
[neospice RC AC deck](https://github.com/razorback16/neospice/blob/be914b8632339b0ae73ff27ccde18af596d3e2db/tests/circuits/rc_ac.cir)
has SHA-256 `9082a19d2b95ef812b199d22788f431f0a471ba6f6b436e3ce4c52f6b5537e9a`.
This publisher did not inform the AC-deck importer. Both mounts recognized
the passive network from the original bytes and produced identical Vult from
that network. Direct conversion of the unprojected deck remained refused.
The uploaded test source and commands were not run.

The compiled Vult response was checked at eight 48 kHz digital frequencies
against an independent RC equation and a separately authored ngspice
reference at bilinear-mapped frequencies. Worst differences against ngspice:
`2.81e-9 dB` and `5.84e-8 degrees`. Changing only the reference resistance by
+20% produced `1.58 dB` and `5.09 degrees` maximum discrepancies, catching
a wrong value. This is an ideal two-component filter, not a physical test
or a claim of equivalent response at the same unmapped analog frequencies.

```sh
python -m scripts.check_neospice_rc /path/to/neospice/tests/circuits/rc_ac.cir
```

Two other independent effect sources did not pass. The original MIT
[circuit-solver RC deck](https://github.com/GUELORD-MWENDERWA/circuit-solver/blob/e114fa9d3344cc6dd7c505e775dfcd7fca51346d/examples/rc_lowpass.cir)
has a 5 V DC source and no explicit sweep. The Apache-2.0
[kicad_skills RC reference](https://github.com/sabas0ba/kicad_skills/blob/57fdfde0544612fe9f96dccf219d92645eeb6f26/tests/fixtures/spice/rc_lowpass.cir)
has a combined AC/transient source and two analysis commands. Each returned
422 for graph and direct conversion on both mounts, with no DSP returned.
They were not patched to fit the grammar. The three earlier Hopexist cases
remain a separate browser-tested, importer-development cohort.

## Synth: numerical control passes; external positive still open

The original
[four CircuitJS examples from one publisher](https://github.com/sharpie7/circuitjs1/tree/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits)
(`relaxosc.txt`, `555square.txt`, `vco.txt`, `eclosc.txt`) were submitted with
the CircuitJS MIME type to both mounts. All 16 graph and direct-conversion
requests returned 422, without DSP. The source forms include a bipolar
op-amp relaxation oscillator, a 555 at a different rail, a voltage-controlled
oscillator and a transistor LC oscillator. These are not the supported
fixture's models. The external relaxation oscillator's simple ideal RC
estimate (113.78 Hz) does not qualify the product because no DSP was produced.
A [second source](https://github.com/arwidcool/BetterSPICE/blob/484838e763e3d5432b6125e7eea60af41f07e1ea/tools/netlist-golden/oscillators.cir)
was also refused by both graph routes. That file is a multi-circuit bundle,
not a single oscillator fixture; it cannot be counted as 23 cases.

The **authored** two-timer reference, checked without an audio render,
classified 4 of 8 ngspice RC clock edges at the nominal one-shot width and
all 8 when the pulse was shorter. The ideal gate frequency was 133.583 Hz
and matched the sampled edge timing within 56 ns. This is isolated RC and
hysteresis evidence, not a vendor LM555/NE556 model or physical synth.

## Compressor: numerical control passes; external positive still open

Three unchanged schematics from the CC BY-NC-SA 4.0
[DRC-Project](https://github.com/ShaunG-RU/DRC-Project/tree/700a5676bb7aa256ecc70551d0e95ede5ce165d8/LTspice)
were checked locally: RMS Based Compressor, Alternative Design and
Knee Control. The exact LTspice drawings were refused as CAD on both graph
routes (415), and direct conversion also returned 415 on both mounts.
Forcing a raw text upload exposed the source encoding (422).
A separate UTF-8 diagnostic was also refused because an ASC drawing is
not a SPICE netlist. That diagnostic was not scored as an original. The
drawings use part families such as THAT4305, LTC1966/THAT2181A and
THAT2180A/VCA824, not the authored gain/detector contract. No third-party
model libraries were executed.

The **authored** feed-forward circuit remains a numerical positive:
compiled C vs independent ngspice at 44.1, 48 and 96 kHz was within
4.68 µV at the output, with 10 ms attack and 80 ms release. An intentionally
doubled release measured 160 ms. This does not qualify a third-party
compressor or a commercial emulation.

## Decision

The ten single-file intake cases cover five publishers: one new export
and nine valid refusals. The multi-circuit BetterSPICE bundle and authored
positive controls are outside that count.

This wave adds one untouched external effect positive, not a passing
Factory gate. Next positive synth and compressor candidates need a
separately licensed portable netlist and independent reference data:
startup/period for the synth; static gain plus attack and release for
the compressor. Schematic recognition, playback, DAW and hardware
equivalence are separate claims.

## Follow-up: bipolar relaxation boundary

The original [CircuitJS relaxation drawing](https://github.com/sharpie7/circuitjs1/blob/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/relaxosc.txt)
specifies a bipolar output limit, a ground-referenced feedback divider and
a stored capacitor voltage. An independently authored ngspice RC and
hysteresis model used the documented circuit values: ±15 V, a half-scale
divider, 10 kΩ and 400 nF. It does not execute the input drawing, recreate
the CircuitJS op-amp solver or generate a sound file. Reproduce with:

```sh
python -m scripts.check_bipolar_relaxation_reference /path/to/original/relaxosc.txt
```

For the ideal low state, the timing capacitor approaches −15 V until it
crosses −7.5 V. After the first edge, the ideal steady period is
`2 RC log(3)`. With the stored capacitor value, the first rising edge was
2.331 ms; with a zero capacitor and the same selected low state it was
2.773 ms. Both cases settled at 113.780 Hz; simulated first-edge and
period errors were below 26 ns against the closed form. Halving the
maximum solver step changed corresponding edge times by at most 0.103 µs.

Changing the rails to 0/5 V without rebiasing, with the initial capacitor
inside the new range, yielded no rising edges in 40 ms at either step:
the lower switching point coincides with the low-state asymptote. Thus
forcing the source into an unmodified unipolar profile would erase
oscillation, and dropping stored state would alter the initial phase.
This is a numerical ideal reference for a previously refused external
file. Edge timing from the original simulation engine and product DSP
export remain unverified; this adds no Factory positive.

### Asymmetric ideal reference control

The same offline command also checks a separately authored RC circuit
with +12/−8 V limits, a 30 kΩ feedback resistor, 10 kΩ to ground,
12 kΩ timing resistance and 500 nF timing capacitance. Its two
half-cycle lengths differ; the ideal switching thresholds are −2 and
+3 V. The one-quarter divider is intentional: a 1:1 divider cannot
detect swapping its two resistors.

At the same two ngspice step sizes the authored case measured about
0.925 ms to the first rising edge and 159.038 Hz steady state. The
maximum fine-step period error was 23 ns. Swapping only the divider
resistors changed the measured period by over 17 ms. This is an
ideal-rail model discrimination check, not validation of a native
source importer, a finite op-amp or a DSP export.

```sh
python -m unittest discover -s tests -p test_bipolar_relaxation_reference.py
```

### Original CircuitJS engine: retaining state is not the same as Reset

The upstream [CircuitJS numeric trace harness](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/cxx/tools/simtrace.ts)
was run at revision `602b43ac2c3b17ca7afcd6a2649ead84bec6054f` with
Node.js 24.24.0. The upstream checkout's
[relaxosc.txt](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/ts/public/circuits/relaxosc.txt)
is byte-identical to the original linked above. No circuit file is
bundled here. In that exact checkout, install the locked dependencies
in `ts` and `cxx/tools` with `npm ci --ignore-scripts`, then run:

```sh
python -m scripts.check_circuitjs_relaxation_engine /path/to/circuitjs1 /path/to/original/relaxosc.txt
```

Each case reads 8,192 numerical simulation steps. The checker observes
the output rails, timing node and feedback divider. It reports a sampled
bracket for abrupt transitions rather than interpolating a precise
analog edge. It does not use the engine's optional WAV output.

| Input or control | First output sample at or above +10 V | Settled frequency |
| --- | ---: | ---: |
| Original, saved state kept | 2.359 ms | 113.074 Hz |
| Original, upstream full Reset | 34.078 ms | 113.074 Hz |
| Only saved capacitor voltage zeroed | 2.797 ms | 113.475 Hz |
| Only maximum step halved | 2.344 ms | 113.475 Hz |
| Only timing capacitance doubled | 4.688 ms | 56.738 Hz |

The original first complete negative-to-positive transition was bracketed
by 2.344 and 2.359 ms. Under the full Reset control, the node first
crossed +10 V at 34.078 ms, while the first subsequent complete rise from
the negative rail was bracketed by 40.141 and 40.156 ms. Near-zero
startup movement was not counted as a square-wave edge. The earlier
2.773 ms ideal result for zero capacitor **with an explicitly selected
low state** is consistent with the capacitor-only control, not with
resetting the whole engine. This shows why a model must declare which
saved states it preserves. It does not make the Circuit2DSP exporter
accept the original or prove hardware equivalence.

### Bipolar relaxation: startup agreement does not establish phase agreement

Run the numeric comparison against the same pinned CircuitJS checkout and
original drawing listed above:

```sh
python -m scripts.check_circuitjs_bipolar_phase /path/to/circuitjs1 /path/to/relaxosc.txt
python -m unittest discover -s tests -p 'test_circuitjs_bipolar_phase.py'
```

The simulator runs the original unchanged and three step-only diagnostic
copies. Over 120 ms all four traces show 27 complete transitions across
±10 V. The ideal RC model predicts ascending and descending transitions
from the saved capacitor voltage; the comparator pairs these by ordinal
and polarity. Error is the distance to the enclosing simulator interval,
not distance to a guessed exact switching time.

| Simulator step | First edge distance | Maximum distance | Above one 48 kHz frame |
| ---: | ---: | ---: | ---: |
| 15.625 µs (original) | 12.84 µs | 725.91 µs | 26 of 27 |
| 7.8125 µs | 5.03 µs | 311.85 µs | 25 of 27 |
| 3.90625 µs | 5.03 µs | 108.73 µs | 23 of 27 |
| 1.953125 µs | 1.12 µs | 54.04 µs | 17 of 27 |

Using zero instead of the declared capacitor voltage in the model on the
unchanged trace makes the first error 413.21 µs. This is a counterfactual
model initialization, **not** the engine's Reset command. Refinement reduces
the error but does not establish equivalence to either the original file's
chosen simulation step or the most refined trace. A model that passes only
a startup or frequency check can still miss later transitions. The comparison
is numerical only; it does not render audio, qualify an export, or test
hardware. Studio remains inspection-only for this profile.

### Original 555 with resistive output feedback

Use the pinned CircuitJS engine above and its
[original 555 square-wave circuit](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/ts/public/circuits/555square.txt).
The probe disambiguates the timing capacitor node from the open discharge
pin. Its first complete low-to-high transition is at 10 µs; the first
fall is at 3.280 ms and seven rising transitions occur in 30 ms. An independent
RC calculation using the 1 MΩ supply bias, 10 kΩ output feedback (+1 Ω from
the upstream output model), and 300 nF predicts 3.263 ms to the first fall.
Steady high and low intervals differ from the calculation by less than 11 µs.

A negative control replaces **only** the 1 MΩ supply bias with 10 kΩ.
It still falls once, at 1.660 ms, but the timing node settles at 5.00025 V,
above the trigger threshold (~3.33 V), so it never retriggers in the 30 ms
window. This is not the conventional 555 discharge-pin topology. A compiler
cannot infer conventional timing merely from the chip type. The numerical
bench is not Studio import, hardware qualification, or DSP export.

```sh
python -m scripts.check_circuitjs_timer_feedback /path/to/circuitjs1 /path/to/555square.txt
python -m unittest discover -s tests -p 'test_circuitjs_timer_feedback.py'
```

### Original VCO: convergence at the control ramp wrap

Use the [pinned original VCO drawing](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/ts/public/circuits/vco.txt)
with the same official CircuitJS engine. This bench audits the run length
and the simulator stop marker, not just its process exit code.

```sh
python -m scripts.check_circuitjs_vco_wrap /path/to/circuitjs1 /path/to/vco.txt
```

The unmodified drawing completes 6,400 of 8,192 requested steps. The last
valid sample is at 100 ms, just before the 10 Hz control ramp wraps.
The engine reports a convergence failure. Reducing only the ramp ceiling
from 5 V to 4.9 V still fails at the wrap; holding the control at 4.9 V
instead fails before the first step, while fixed 3 V completes the window.
Halving the original step to 7.8125 µs completes the full 128 ms window
and resumes switching after the wrap. These controls distinguish an
incomplete trace and show sensitivity to both initialization and time step.
They do not identify the exact failing device, certify a stable 5 V range,
or demonstrate a physical circuit limit. Do not qualify a conversion by
discarding the stop marker or substituting the refined deck for the original.

The same five inputs can be assessed with `--compare-solvers`. At the
pinned revision, automatic selection, forced dense, and forced sparse all
agree on how many steps are reached and how many full rising transitions
are observed, including after the first wrap. The original still stops at
6,400 steps and the half-step variant still completes 16,384 steps with
six rising crossings after the wrap in each mode. The forced sparse trace
is not byte-identical to the dense trace where samples exist. Thus changing
the linear solver alone does not rescue this batch, and sample-byte equality
is not necessary to establish agreement about these observed boundaries.
The analysis does not isolate the nonlinear convergence mechanism.

### LTspice compressor file inventory (no simulation)

```sh
python -m scripts.inspect_ltspice_asc /path/to/compressor.asc
```

This separately inventories the unchanged DRC-Project Version 4 drawings
named above. It records the original byte digest, symbol counts,
explicit `Prefix X` attributes, embedded subcircuit declaration names
and incidences of file-reference directives. UTF-8 is preferred; these
three originals required the Windows-1252 fallback.

| Original drawing | Symbols | Explicit X instances | X instances with at least one uniquely matching name |
| --- | ---: | ---: | ---: |
| RMS Based Compressor | 53 | 2 | 2 |
| Alternative Design (DRC.asc) | 57 | 1 | 1 |
| Knee Control | 200 | 32 | 10 |

The other 22 explicit X instances in Knee Control reference the `star\ sign`
symbol without a literal model attribute. No external file-reference
directives were found in these three drawings. That does **not** mean a
drawing is self-contained: symbol definitions and default model mappings
may matter, and a matching declaration name does not establish pin order,
parameter binding, support for the model, or even net connectivity. The tool
does not open dependencies, emit a netlist, run a simulation, or change the
Studio conversion gate. The original drawings and their embedded model
bodies are not redistributed here.

The same tool can compare explicit symbol definitions without searching
an LTspice install or opening model libraries. Supply the symbol name
exactly as printed in the report and the corresponding file explicitly:

```sh
python -m scripts.inspect_ltspice_asc "Knee Control DRC.asc" \
  --symbol 'star\ sign' 'star sign.asy' --symbol TL072 TL072.asy
```

Eight symbol definitions from the same pinned commit were checked. The
22 `star\ sign` placements use a symbol with no declared pins or model
attributes; they are not 22 missing electrical models. The 27 TL072
placements do use a five-pin symbol whose default references the separate
`TL072.sub` file. The follow-up below compares its declaration without
executing it. The available
definitions match the declared port counts for THAT2181A (8), 4305RMS
(6), 4305VCA (7), THAT2180A (7), VCA824 (11), and the pot and exppot
(3 each). This checks ordered pin declarations and arity, not the actual
drawing connectivity or model binding. Other symbol instances remain
unexamined. No source assets were added to the repository.

The follow-up pins all three original files from the same Knee Control
directory. It compares the text from `.SUBCKT TL072` through `.ENDS` after
decoding the drawing's escaped newlines and normalizing line endings.
The two declaration blocks are identical, not competing model bodies.
The symbol's SpiceOrder maps the five declared slots to In+, In-, V+,
V-, and OUT in that order. This rules out different TL072 declaration
bodies in those files; it does not establish how LTspice resolves
duplicate declarations or which model the 27 placements actually use.
A generated netlist from that drawing, including its symbol resolution,
is still needed to verify binding and connectivity.

```sh
python -m scripts.check_ltspice_tl072_duplicate \
  'Knee Control DRC.asc' TL072.asy TL072.sub
```

The CLI checks all three original digests and emits only metadata and
hashes. It neither searches for model files nor executes any SPICE.

Studio also accepts `.asc` as read-only input through the Python circuit
service. Import the drawing using the file chooser; the JSON download
reports encoding, symbol and declaration counts, and the source digest.
It does not load symbol definitions, follow model references, generate a
netlist, or replace the active circuit. The browser refuses a report
whose digest does not match the upload.

The three pinned Windows-1252 originals above are accepted as typed ASC
on both local mounts. The actual Chromium check uses Knee Control,
downloads the metadata, checks that the active circuit survives, and
rejects both a malformed Version header and a mismatched response digest.
It uses no DSP or playback:

```sh
CHROMIUM_PATH=/path/to/chromium node scripts/check_bipolar_circuitjs_browser.cjs \
  http://127.0.0.1:3000/ 'Knee Control DRC.asc' asc
```

### CircuitJS ECL tank: sustained swing, not frequency alone

The original [ECL oscillator](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/ts/public/circuits/eclosc.txt)
uses a 100 mH / 50 µF tank. The LC formula predicts 71.176 Hz.
The pinned CircuitJS engine ran the unmodified drawing for 600 ms at
its native 100 µs step: the wired tank/output node reached 1.194 V
peak-to-peak after 400 ms, with a late frequency of 71.101 Hz measured
at rising 0.3 V crossings. Halving the step gave 71.110 Hz. A real
simulator reset shifted the first rising crossing from 10.974 ms to
66.307 ms without changing the late frequency materially.

Changing only the tank shunt from 4,474 Ω to 100 Ω left weak zero
crossings near 71.148 Hz but only 1.846 mV peak-to-peak late in the
trace, and no rising 0.3 V crossings. Frequency alone would not reject
that control. Both resistor current probes are checked against the
single exposed tank/output node, not against the common emitter.

```sh
python -m scripts.check_circuitjs_ecl_tank /path/to/pinned/circuitjs1 /path/to/eclosc.txt
```

These are numerical traces and an ideal frequency cross-check, not a
transistor-level independent simulation, physical measurement, or DSP
export. The upstream drawing is not redistributed.

An independent ngspice check wires the transistor contacts from the source
drawing and uses a charge-free NPN model with the drawing engine's default
IS, forward/reverse beta and disabled junction storage. Saved inductor
current and capacitor voltage are applied explicitly using UIC. The
zero-storage control is cross-compared with CircuitJS Reset; it is not a
copy of that simulator's internal reset protocol.

Across the native-step, refined-step and zero-storage/reset pairs, the
largest differences were 0.0121 Hz in late frequency, 0.773 mV in late
peak-to-peak swing, and 0.160 ms in the first rising 0.3 V crossing. The
refined ngspice result is 71.113 Hz and 1.193 V peak-to-peak. Its damped
tank was 1.842 mV peak-to-peak. Swapping Q2's collector and base left late
zero crossings near 71.172 Hz but reduced the late swing to 0.186 V and
removed the late 0.3 V crossings. This is cross-simulator evidence for
these explicit models and conditions, not general transistor-model
parity, a DSP export, or a hardware result.

```sh
python -m scripts.check_ecl_ngspice_reference /path/to/pinned/circuitjs1 /path/to/eclosc.txt
```

#### Fixed-step ECL experiment: acceptance contract

Before comparing the fixed-step candidate, freeze this lab contract.
Compare the wired tank/output, common emitter, and inductor current with
the independent ngspice deck over 600 ms, using both saved LC state and
zero LC storage at 44.1, 48, and 96 kHz. Use a maximum ngspice step of
6.25 µs and cross-check it at 3.125 µs on the same six sample grids.
Do not align or fit phase, levels, or initial state. Require maximum
absolute differences of 3 mV at the tank and emitter, and 120 µA on the
inductor. For rising 0.3 V edges, require the same ordinal count and
a maximum time difference of one candidate frame. Apply the same bounds
to the reference refinement and require two unchanged reference runs
before using the reference as a repeatable baseline if it changes.

At 48 kHz, a plain Euler step with the same devices and initial state
must fail at least one comparison. A failed candidate stays experimental.
This test does not qualify real-time execution, a plugin, an audio file,
or a product export.

The candidate resolves the shared-emitter KCL with a bounded Newton solve
and advances the LC state with RK4. All six comparisons with the finer
ngspice reference passed without shifting, scaling, or fitting: maximum
tank and emitter differences were 27.81 µV and 26.72 µV, the inductor
difference was 0.604 µA, and the largest rising-edge difference was
0.105 µs. There were 42 rising crossings with saved state and 39 with
zero storage in every grid. The reference refinement itself differed
by at most 78.32 µV at the tank and 0.289 µs at a rising edge. Both Euler
controls failed: up to 70.49 mV and 275 µs despite the same edge count.
The results apply only to this circuit and these two startup conditions.

```sh
python -m scripts.check_ecl_fixed_step /path/to/pinned/circuitjs1 /path/to/eclosc.txt
```

#### Native ECL lab: numerical and deadline gates

The C99 process must meet the same sample and ordinal-edge bounds as
the Python candidate, bit for bit across arbitrary block partitions of
one stream and after resetting the initial state. The native experiment
is standalone: double precision, no fast-math, no lookup tables or
product integration. Invalid arguments must not advance its state.

For timing, run three passes of 4,096 consecutive 64-frame blocks at
each rate, with preallocated buffers and a per-rate warm-up. A local
pass requires no overdue blocks on either the elapsed or thread CPU
clock, and a 99.9th-percentile time below half the block period on both.
Report both clocks, all misses and the maximum even if an outlier is
suspected to be scheduling. This is a solo process throughput probe,
not a DAW, hardware, or general real-time guarantee.

The standalone C99 fixture passed the six numerical comparisons and
produced byte-identical output for single blocks, uneven partitions, and
reset/replay of the same initial state. The timing pilot did not qualify:
the 44.1 and 96 kHz runs both had overdue blocks on the elapsed **and**
thread CPU clocks. The worst observed 96 kHz block was 3.568 ms elapsed
against a 0.667 ms period. No scheduling explanation is used to waive
the result. The fixture is not exposed by Studio.

```sh
python -m scripts.check_ecl_native_lab /path/to/pinned/circuitjs1 /path/to/eclosc.txt
python -m scripts.check_ecl_native_lab /path/to/pinned/circuitjs1 /path/to/eclosc.txt --timing
```

The second command returns a nonzero exit when the timing gate fails
even if the numerical cases pass. Its receipt reports each pass
separately rather than pooling away per-pass deadline misses.

A separate POSIX C host removed Python and ctypes from the measurement
path and ran the same per-rate deadline gate. It still missed one block
at 48 kHz and four at 96 kHz on both clocks; 44.1 kHz passed this
measurement. The empty clock bracket had no misses. The four overdue
96 kHz blocks each made 8,704 exponential calls, the per-block median
and well below the measured maximum of 11,264. Counts came from a
separate linker-instrumented build with the same sampled probe sequence;
they were not timed or used as a substitute for full numerical parity.
This rules out Python overhead and an unusually high exponential count
as necessary explanations for those observed misses. It does not
isolate the remaining latency source or clear the original gate.

```sh
python -m scripts.check_ecl_native_clock
```

Factoring the shared-emitter exponent cut the median wrapped
`exp`/`expm1` calls per 64-frame block from 8,704 to 3,904 at all
three rates. The same-host paired clock run alternated which build ran
first across rates. Median thread CPU time dropped from 101–103 µs to
62–63 µs per block. All six numerical ngspice comparisons and the
split/reset checks still passed. Direct baseline/candidate comparison
over the six runs differed by less than 10 fV at either voltage node.

The deadline gate still failed: the optimized build had zero misses at
44.1 kHz, two elapsed-only misses at 48 kHz, and two misses on both
clocks at 96 kHz. In particular, the slowest 96 kHz elapsed block was
1.627 ms against 0.667 ms. Lower median cost does not make the tail
safe. This remains a lab optimization, not a Studio export.

```sh
python -m scripts.check_ecl_native_clock --compare-baseline
```

The paired command requires the pinned baseline commit in the local
Git history, verifies its source digest before compiling, and reports
both builds separately under the existing timing gate.

### Discrete compressor: exact drawing and waveform output commands

The [Bosco de Rauglaudre, Titouan Bocquet and Gavin Mac Aonghusa project](https://github.com/bosco-drg/Analog-Compressor-Pedal/tree/7faae433960eb6cc527425becd38e866b9630e2f)
provides an LTspice drawing and a KiCad schematic. This audit read only
those two files. No upstream assets or recordings are bundled here;
the repository root did not show an explicit reuse license. These are
two source documents, not two verified copies of an as-built circuit.

- [LTspice drawing](https://github.com/bosco-drg/Analog-Compressor-Pedal/blob/7faae433960eb6cc527425becd38e866b9630e2f/LTSpice/Circuit_complet_avec_Adaptation.asc):
  SHA-256 `8ab3baefd7459d31b1551e2914b302cc89b46dea6a97a5e5392f2fa339ea4e60`.
  The exact file has 38 symbol placements and two active waveform
  output directives. The Studio now calls them out without executing
  them or showing their arguments. They are not model-file imports
  and are counted separately. Export remains refused.
- [KiCad schematic](https://github.com/bosco-drg/Analog-Compressor-Pedal/blob/7faae433960eb6cc527425becd38e866b9630e2f/pedaleGuitareComp/pedaleGuitareComp.kicad_sch):
  SHA-256 `1d69b49c08b26c060100a1b3f6eea39e6ceeafb7a6c9eb4c36cff81f5078c9ce`.
  KiCad 10.0.8 exported 42 components, 30 nets and 98 contacts.
  Studio preserved the topology for review but refused DSP at D1,
  without substituting a diode or projecting a partial design.

Use `python -m scripts.inspect_ltspice_asc` with the pinned drawing for
the static counts, or `node scripts/check_bipolar_circuitjs_browser.cjs
<loopback-server> <pinned-drawing> asc-wave` for the browser upload.
No media was retrieved or rendered, no model library was resolved, and
this is not compressor fidelity or a Gate 8 pass.
