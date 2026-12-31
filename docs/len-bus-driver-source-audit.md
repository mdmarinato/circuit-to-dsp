# Len Popp Bus Driver source audit

## Checkpoint 244

Pinned original [Len Popp Bus Driver](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Bus-Driver), exact source, PCB, project and author README byte identities. Author labels the design CC BY 4.0. Source material is not redistributed. Native root is one reachable file and one sheet; KiCad exports without diagnostic. Inventory: 24 components, 22 nets, 84/84 declared numbered contacts, explicitly excluded pinless A1. Original PCB has 84 numbered pad identities across 23 electrical refs, two padless footprints G2/G4 and no anonymous pads. Contact partitions match, but literal labels differ on seven contacts across five partitions. Do not equate renamed identical partitions with literal label equality or copper continuity.

Original same-revision DRC exit 5: 67 general warnings, nine unconnected errors, 32 schematic parity warnings (two extra footprints, 23 field mismatches, seven net conflicts). No source modification, waived refusal, or full-source/physical claim. Retain the panel and bus outputs as independent, and the explicit switch isolation and two grounded input normal contacts; next step is complete literal contact ledger and independently bounded simulation.

- [Native source and PCB declared-partition receipt](../database/source-revision-audits/len-bus-driver-intake-244.json)
- [Original DRC receipt](../database/source-revision-audits/len-bus-driver-drc-244.json)

## Checkpoint 245

Complete literal source ledger, 24 components / all 84 declared contacts. R1/R2 1 MΩ input shunts, R3-R6 270 Ω, four independent TL074 post-resistor feedback sense paths (not before the series resistors). J1/J3 grounded normal, J2/J4 explicit unconnected output normals. J5 +5V contact 6 explicitly unconnected. DPDT commons 2/5 are CV/gate bus, throws 1/4 connect separate buffered paths and 3/6 are explicit unconnected. Both front/back 5-pin connector pairs agree. Five independently copied contact mutations (feedback sense, normal, bypass, mating, unused +5V) refused. This is topology only, not the finite amplifier, actual switch, power or physical circuit.

[Literal contact ledger and negative controls](../database/source-revision-audits/len-bus-driver-topology-245.json).

## Checkpoint 246

Actual isolated ideal reference, four input jack masks, both fixed DPDT positions, both independent basis drivers, 0/1 kΩ external source, four external loads (10/22/47/100 kΩ), literal 1 MΩ input shunts, 270 Ω post-resistor feedback. 32/32 cases match independent analytic transfer across seven frequencies and 2,688 complex input/output/raw probe observations, max 1.76e-8 V (1e-6 V boundary). Wrong pre-resistor feedback controls refused (0.0263 and 0.00571 V output errors). An open switch explicitly disconnects the bus drive; its zero bench voltage is from the defined ground-referenced load, not a driven-zero assumption. No finite TL074, supply or actual bus interaction/physical certification.

[Ideal signal receipt](../database/source-revision-audits/len-bus-driver-ideal-246.json).

## Checkpoint 247

Actual isolated parser diagnostics for the exact manufacturer TL074 model: MIF-ERROR undefined POLY model and circuit not parsed, despite zero library command status. No original voltage inferred. Separate exact linear-POLY translation of four amplifiers, nominal +/-12 V and diagnostic +/-15 V ideal supplies. 64 fixed basis cases, seven frequencies and six output probes: 2,688 actual AC observations. All 80 active transfer verdicts fail the strict ideal 0.001 dB/0.05-degree gate (max 0.000279 dB / 0.693 degrees); all 304 idle verdicts pass (observed zero). This identifies real finite-macro/ideal difference, not original vendor, package, diode power, bus contention, switched transient, or physical qualification.

[Translated vendor AC receipt](../database/source-revision-audits/len-bus-driver-vendor-247.json).

## Checkpoint 248

Four separate internal buffer fits with both inputs patched, split by rail, fixed DPDT state, driver and external source impedance. 16 real translated-vendor basis cases, 1,632 AC observations over nine training and eight disjoint holdout frequencies. All 32 independent active paths pass both order 0/1 (max 0.000533 dB / 0.0000426 degrees) and 1/2 (near reference arithmetic precision). All 64 higher order 2/3 and 3/4 candidates are rank deficient and refused. No refit. All 32 idle and 16 measured bus-switch relationships pass, observed zero residual. Analog fitted signal only, not original model, compiled kernel, dynamic switch, supply or hardware.

[Disjoint fit and refusal receipt](../database/source-revision-audits/len-bus-driver-fit-248.json).

## Checkpoint 249

Frozen both 0/1 and 1/2 fit orders; 64 actual translated-reference basis cases covering all four input masks, switch positions, both rails and both source impedances, eight new disjoint frequencies. 3,072 actual AC observations; each order passes all 80 active and 304 idle port verdicts without refit. 0/1 max 0.000427 dB / 0.0000312 degrees, 1/2 max 1.74e-14 dB / 1.96e-14 degrees. Keep internal bus-buffer outputs distinct from external bus terminals; an open external bus has only the defined bench load. Analog reference fit only, not a compiled or physical circuit.

[Frozen all-mask holdout receipt](../database/source-revision-audits/len-bus-driver-holdout-249.json).

## Checkpoint 250

Actual joint Vult JS/native four separate states and two bus terminal observations, 64 compiled configurations (32 each at 48 and 384 kHz). 4,096-sample impulses; exact closed-bus alias/open loaded-zero observations. Each implementation at 48 kHz passes 2,528/2,688 nominal observations, retains 160 refusals; 2,304 mapped in-range pass and 384 above 40 kHz are expressly refused. At 384 kHz all 2,688 nominal and 2,688 mapped observations pass per implementation (max nominal phase 0.003126 degrees). Max JS/native impulse difference 5.32e-6 V, final 64-sample residual 1.51e-10 V; no bit identity or infinite-tail inference. This is internal-rate discrete signal only; actual causal oversampling and hardware remain separate.

[Compiled discrete receipt](../database/source-revision-audits/len-bus-driver-discrete-250.json).

## Checkpoint 251

Actual causal 48 kHz host with eightfold interpolation, unmodified bilinear frozen kernel compiled JS/native, and decimation, all 32 fixed configurations and two drivers, 13 frequencies and six ports. Each implementation passes all 1,040 active and 3,952 idle observations for both absolute delay-aligned and independent wire-relative criteria (4,992 each). Max absolute 0.0003563 dB / 0.003126 degrees, wire-relative 3.64e-7 dB / 0.003126 degrees. Wire delay 64 samples, JS partition exact, native reset exact, exact closed terminal alias/open loaded-zero, peak JS/native impulse difference 2.96e-8 V (not bit identity). The previous native-rate 48 kHz refusals remain; this separate host does not qualify power, nonlinear behavior, dynamic switch, bus interaction, plugin or hardware.

[Causal host receipt](../database/source-revision-audits/len-bus-driver-host-251.json).

## Checkpoint 252

Isolated 1 µA AC current injection at four external terminals, all fixed input/switch states, explicit respective grounded bench loads, zero independent AC source stimuli. 128 cases each ideal and separately translated finite model, 4,096 complex probe observations per model. All 512 ideal impedance verdicts match independent formula max 2.92e-11 Ω. 128 open-bus cases equal the explicit load within 2.92e-11 Ω and show zero cross-probe voltage; no deembedded source impedance asserted. 384 driven-terminal finite macro observations yield deembedded impedance magnitudes 0.0034836–4.874705 Ω. This is small-signal isolated model analysis, not connecting two actual bus drivers, switching dynamics, actual diode rails or hardware.

[Isolated terminal impedance receipt](../database/source-revision-audits/len-bus-driver-impedance-252.json).

## Checkpoint 253

Exact original MBR150RLG and [manufacturer MBR150/D June 2025 Rev. 9](https://www.onsemi.com/download/data-sheet/pdf/mbr150-d.pdf). DO-41 style 1 pin 1 cathode band, pin 2 anode; original symbol K/A and rectangular pad 1 correspondence on D1/D2 checked without claiming actual assembly. Visually reviewed Figure 1 and 12 vector intersections of labeled 25 C typical forward graph, 20 mA to 3 A; 100 mA 0.38578 V, 1 A 0.64267 V, graphical reading intervals only. Separate maximum pulse values 0.55/0.75/1.0 V at 0.1/1/3 A. No extrapolation below 20 mA, no part tolerance estimate. [Manufacturer documentation index](https://www.onsemi.com/design/technical-documentation?rpn=MBR150&type=models) retrieved but no exact electrical model obtained; not evidence that none exists. Original PDF/model not redistributed; power path and physical qualification remain blocked.

[Official diode evidence and graph readings](../database/source-revision-audits/len-bus-driver-diode-253.json).

## Checkpoint 254

128/128 actual isolated DC translated-macro signal cases with +/-12 V nominal or +/-15 V diagnostic ideal rails and original 10 µF/100 nF nominal caps. Positive/negative current demands 45.577–56.776 mA / 45.559–56.788 mA; within the numerical typical diode graph domain, but not a qualified physical demand. Separate no external load unity-follower controls at 25 C +/-15 V with one/four independent macro instances, near-zero output 10.97 µV, give approximately 14.194 mA per instance. The official [TI SLOS080W July 2025](https://www.ti.com/lit/ds/symlink/tl074.pdf) TL07xBC no-load quiescent table gives 1.4 mA typical, 2.5 mA max per amplifier. This closed-loop near-zero check is not the exact manufacturer open-loop test, but both controls exceed the current screen by more than 5.67x. Retain rejection; no extrapolation, diode-drop inference, replacement current, or actual power qualification.

[Ideal-rail demand and quiescent control receipt](../database/source-revision-audits/len-bus-driver-supply-254.json).

## Checkpoint 255

Actual simultaneous independent synthetic AC multitone through 48 kHz causal 8x host, three disjoint tones per input, all 32 fixed configurations. Each implementation passes all 240 active and 912 idle spectral comparisons under both absolute and wire-relative criteria; max absolute 0.000269 dB / 0.002069 degrees, idle peak 2.22e-9 V/unit. Joint versus isolated sum and JS partition differences zero for these test inputs, native reset and bus-terminal relation exact, JS/native peak 1.74e-8 V (not exact bits), final 64 samples below 1.31e-49 V. This is AC signal superposition, not a gate threshold, dynamic switch, rail behavior or hardware result.

[Simultaneous multitone host receipt](../database/source-revision-audits/len-bus-driver-nonimpulse-255.json).

## Checkpoint 330

Freeze all 32 exact source-derived fixed rail, two input normal states, switch
states and source-impedance configurations, with original source, generated
code and host identities from CP251 and CP255. Verify every prior basis
gate and simultaneous observation (240 active / 912 idle, both absolute and
wire-relative JS/native) against their pinned receipts, separately retain the
CP254 actual power refusal and open-bus/interaction limitations. Six outputs
are observations, not six independent real drivers. No new execution, actual
power, original vendor model, dynamic switch or physical qualification.

## Checkpoint 331

Reproduce exact original compiler generated code/source/harness for all 32
fixed profiles. Actual two basis and wire captures, simultaneous bounded
dyadic input with six observations, exact reset and closed-bus alias/open
loaded-zero relation. Wire paths remain CV and gate distinct at 64 samples.
Alternate compiler admission requires exact generated identities and the
same actual trace hashes, with its compiler label retained. Original
compiler captures are not a claim of actual alternate compiler execution.
No actual power, bus-device interaction, original model or physical claim.

## Checkpoint 332

Actual simultaneous independent bounded two-channel AC-deviation holdout at
610/19,270 Hz and 1,870/16,430 Hz against independently measured translated
TL074 AC. Exact 32 fixed profiles, six observations, 768 comparisons: all
160 active and 608 idle pass original gates, worst 0.000247944 dB /
0.00279338 degrees, idle 1.36669e-9 V/unit. Native reset and terminal
alias/open-zero exact; selected compiler witness enforced. No qualification
of gate thresholds, dynamic switches, power, interaction with actual bus
devices, original vendor model, or physical hardware.

## Checkpoint 333

Explicit opt-in exact fixed two-input/six-observation source/native host bundle,
e.g. `python scripts/export_scoped_bus_driver.py --rail 12 --jacks 1 1 --switch 0 --source-ohm 1000 --out build/bus-driver-reference`.
Separate CV/gate input and six named observation columns, fixed original switch
state, four bench loads, and independent terminal/buffer semantics in the manifest.
Exact source, simultaneous receipt and actual compiler trace gate before atomic
publication. Original power-current refusal and bus interaction/threshold/hardware
limits remain; no default profile, plugin or whole circuit qualification.

## Checkpoint 334

Bounded plain numeric two-input CSV runner (in1=CV, in2=gate AC deviation)
requires explicit 48 kHz and ±0.1 V, up to 65,536 frames / 8 MiB. All six
observation columns are named in their exact order, retaining 64 samples of
latency. Actual compiled trace witness, exact open loaded-zero/closed alias
relation, file identities and six separate peaks in report; invalid input
does not publish output. Tests exercise both real compiled open and closed
profiles. No gate threshold, power or connected bus-device claim.

## Checkpoint 335

Independent actual file-runner holdout with disjoint 830/18,370 Hz and
2,390/15,730 Hz inputs, 4,096 settling samples, 4,800 coherent samples
and 512 zero tail. Across the exact 32 fixed conditions, all 160 active
and 608 idle signal observations pass unchanged limits; max error
0.000435960 dB / 0.00241781 degrees, idle 2.66570e-9 V/unit. Every
actual CSV file identity, selected host and known terminal relation captured.
This is bounded signal evidence only, not power, logic threshold or hardware.

## Checkpoint 336

Deterministic source-only archive with the 32 fixed conditions of one Bus
Driver circuit, per-choice exact compiler/source/trace and actual file-runner
evidence, six named observations, and four explicit bench loads. Idle-only
conditions have null gain and phase, not invented measurements. No
executable or original CAD/vendor model included; trusted compiler admission
is separate. Original power refusal and bus interaction/hardware limitations
remain explicit.

## Checkpoint 337

Generate deterministic static metadata and a single 32-condition source-only ZIP
for offline use, with actual SHA-256 and byte length in the inventory. The
mandatory fast Studio check verifies reproduction from pinned receipts; no
compiler or executable on the download path.

## Checkpoint 338

Separate fixed Bus Driver reference Studio page, selectable rail, CV/gate
patch, fixed DPDT condition and source impedance. It labels six observations
and exact bench loads, power-current refusal and no actual bus interaction.
Per-choice runner evidence and idle-only unknown gain/phase; exact local
commands and a source-only archive. HTTP root/prefixed service mounts
verify exact static asset digests and refuse tampering. No live audio or
browser numerical runtime yet. Node and actual HTTP checks passed.

## Checkpoint 339

All 32 exact frozen Vult profiles compiled as static JavaScript factories,
using the original pinned FIR literals. Actual two-input/six-observation
48 kHz causal 8x Node runtime validates finite bounded frames, retains
separate CV/gate wire paths and 64-sample latency, and enforces the exact
fixed closed alias/open loaded-zero terminal relation. All profile basis
and disconnected-input controls, repeat reset and partition tests pass.
Separate independent implementation and analog holdout required before
Studio numerical execution. Original power/physical refusals remain.

## Checkpoint 340

Independent earlier causal JS interpolation/decimation oracle, with Python
polyphase and separately compiled Vult JavaScript, compared against the new
fixed browser-compatible runtime for all 32 conditions. Across all six
observations and 512 dyadic independent input frames, difference stays below
1e-12 V. This qualifies implementation agreement, not new analog or hardware.

## Checkpoint 341

Actual browser-compatible fixed JS runtime evaluated at new disjoint 1,130/17,930
Hz and 2,570/15,170 Hz simultaneous tones, compared to independently measured
nominal translated TL074 AC. All 160 active and 608 idle observations for
32 exact fixed profiles meet original gates (max 0.000153928 dB / 0.00224711
degrees, idle 1.51225e-14 V/unit). Actual source and JS identities, exact repeat,
block continuity and fixed terminal relation retained. Node numerical execution,
not live browser audio, power, gate threshold or hardware qualification.

## Checkpoint 342

Extend the shared strict local CSV utility to the exact six named Bus Driver
observation header and a deterministic two-input bounded fixture, preserving
the prior two-output default and signed-zero numeric serialization. Actual
runtime tests check open loaded-zero versus closed alias, all six separate
peak/RMS and output columns, and refuse a reordered or incorrect observation
header. Attenuverter regression and HTTP asset gate pass after helper update.

## Checkpoint 343

Generate exact per-choice local static JS evidence from CP341 receipt with
source/JS identities, active/idle counts and finite errors or null gain/phase
for idle-only cases. Selector admission refuses changed identities, gains
or missing evidence, or false expansion of actual power/interaction/hardware
qualification. Mandatory Studio build check verifies generated evidence.

## Checkpoint 344

Expose the separately admitted local numerical reference in Studio: two-input
synthetic CSV download/run or explicit bounded 48 kHz local file; all six
named peak/RMS observations and CSV retain exactly 64 samples of delay.
Changing the fixed choice, file or confirmation invalidates previous and
pending results. An unavailable numerical runtime leaves the source-only
reference available, without substitution. Root/prefixed HTTP routes enforce
pinned runtime and evidence bytes. Actual Node, VM stale-result/refusal and
HTTP tests pass; new browser gate remains separate. No audio device, logic
control, power or physical claim.

## Checkpoint 345

Mandatory actual Chromium gate for the separate Bus Driver numerical page,
HTTP root, prefixed mount and standalone file, at 390 and 1,000 px. Checks
source-only ZIP hash, example/local-file equivalence, all six named observation
columns, exact open-zero/closed-alias and idle-only cases, profile change,
invalid input recovery, no outbound HTTP after source download, no audio
capture and responsive width. Fast Studio 62 Node tests and asset reproduction
passed; real Chromium locally unavailable, so actual browser remains pending
a future exact CI run.
