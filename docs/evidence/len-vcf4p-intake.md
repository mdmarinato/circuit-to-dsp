# Original Len Popp SSI2140 four-pole VCF source intake

The [pinned original project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/VCF-4P)
declares CC BY 4.0 in the module README. This is a distinct four-pole
SSI2140 low-pass circuit, not the CEM3320 state-variable filter or
a generic ladder replacement. The author states that R31 scaling
may need adjustment for chip variation, gives RV9/RV10 trim or fixed
4.7 kΩ alternatives, and documents filter capacitor material choices.
These are source-stated options, not installed or measured facts.
The separate drilled mechanical panel design is not an electrical
sheet reachable from this project's root.

Seven original assets (root, PanelPower sheet, PCB/project, BOM,
README, schematic PDF) are pinned by Git blob SHA-1 and SHA-256.
The [intake](../../scripts/check_len_vcf4p_intake.py) exports fresh
KiCad XML in an isolated work directory. Two reachable sheets,
74 components, 48 nets, 198/198 declared electrical contacts are
represented; strict native schematic/PCB matching still refuses
missing or duplicate declared unit pins. Four anonymous NPTH and
eight anonymous plated pads remain unbound. [Intake receipt](../../database/source-revision-audits/len-vcf4p-intake-519.json).

No original assets redistributed, no guessed SSI2140 behavior,
no full source, copper, self-oscillation, trim, playback or physical
fidelity certification. Next: exact original DRC and pad partitions,
primary pin and calibration documentation, bounded output/control
diagnostics and measured hardware.

## Exact original DRC (checkpoint 520)

The [same-revision original DRC](../../scripts/check_len_vcf4p_drc.py)
produces exit 5: 72 general warnings (68 footprint-library and 4
silk-edge), 8 unconnected errors and 133 schematic-parity warnings
(2 duplicate footprints, 4 extra footprints, 57 symbol-field
mismatches, 70 net conflicts). The six original ignored checks
remain unchanged. [Receipt](../../database/source-revision-audits/len-vcf4p-drc-520.json).
No copper certification, source edits or inferred waiver.

## Exact electrical contact ledger (checkpoint 521)

The [literal topology check](../../scripts/check_len_vcf4p_topology.py)
enumerates all 198 electrical contacts, including every SSI2140
pin. The source's four cells follow C→B→A→D, each with original
10 kΩ feed/feedback, 200 Ω return and 1 nF timing capacitor.
The shared first-cell input pins 9/19 and exponential-control
pins 7/8, separately driven resonance branch, TL074 input
buffer and control summers, TL072 output/resonance amplifiers,
R31 nominal 33 kΩ and original trim contacts are bound without
inferential rewiring. Both mating connector contact maps have
eight identical pins. Seven deliberately altered contact controls
refuse. [Exact ledger](../../database/source-revision-audits/len-vcf4p-topology-521.json).
No chip model, transfer function or physical PCB closure is inferred.

## Primary SSI2140 pin table and nominal calibration boundaries (checkpoint 522)

The [manufacturer datasheet](https://soundsemiconductor.com/downloads/ssi2140datasheet.pdf),
Rev. 3.1.1 March 2023, has exact SHA-256
6b31eac43aed8cb5997e8ec5f73e04b5bc7fae6c7430db285f40a80d3082ad11.
Its 20-pin table is reconciled to the literal source map, including
Q VCA current output pin 9 tied to cell-3 input pin 19, and EXPO CTRL
pin 7 tied to the internal TEMPCO pin 8. The manufacturer gives
nominal 215 µS transconductance at zero EXPO, 160–270 µS limits,
and a typical −18.4 mV/octave table sensitivity versus −18 mV in
its application expression. Its TEMPCO is approximately 890 Ω
at 25 °C and near 1 kΩ powered; the example series resistor is
54.9 kΩ. The literal source 33 kΩ plus 0–10 kΩ trim yields a
different conditional divider ratio; author-noted R31 scaling
variation remains unresolved, not a measured tracking failure.
The Q current input range is 0–500 µA, typical oscillation 222 µA;
20 kΩ source input resistor gives a conditional 4.44 V driver
for that typical case only. No measured oscillation or chip model.
[Exact documentary receipt](../../database/source-revision-audits/len-vcf4p-parts-522.json).

## Literal board contact partition (checkpoint 523)

The [board diagnostic](../../scripts/check_len_vcf4p_board_partition.py)
binds the CP521 and CP520 receipts before parsing original PCB bytes.
All 194 numbered PCB contacts match common schematic contact
partitions bijectively across 48 groups: 124 exact labels and 70
renamed contacts (24 renamed net-label pairs). Four source contacts
are missing from the PCB only on explicitly board-excluded C12/C13
100 nF rail decouplers (+12 V/GND and −12 V/GND); their actual
installation remains unresolved. The board has no duplicate numbered
pads, but four original padless logos share two references; four
anonymous NPTH and eight anonymous plated pads are preserved.
Five mutated board controls refuse. [Receipt](../../database/source-revision-audits/len-vcf4p-board-partition-523.json).
No copper or complete hardware claim and no waiver of original DRC.

## Original DRC connector/parity attribution (checkpoint 524)

The [attribution](../../scripts/check_len_vcf4p_drc_attribution.py)
repeats original DRC in two isolated copies. The J12/J13 connector
origins are in distinct rectangular board outlines and eight shared
labels correspond to eight original unconnected reports. Seven have
anchors inside distinct outlines; the GND zone anchor pair remains
unbound. Both repeats retain identical label/region partitions and
all prior DRC counts while representative track descriptions may vary.
All 70 net-conflict warnings bind to the 70 exact distinct differing
source/PCB contact identities; no unbound subject pads. Four extra
artwork footprint and two duplicate-reference warnings remain.
[Receipt](../../database/source-revision-audits/len-vcf4p-drc-attribution-524.json).
No copper or physical mating certification and no original warning
waivers.

## Forced isolated TL072 output stage (checkpoint 525)

The [isolated original output-stage diagnostic](../../scripts/check_len_vcf4p_output.py)
forces the SSI2140 cell-4 output within its documented nominal ±1 V
range, retains the 30 kΩ/160 kΩ noninverting feedback, 1 kΩ jack
series resistor and ±12 V ideal rails. The exact translated TI TL072
macro produces 303/303 DC points within 10 mV of the independent
gain/load equation (worst 0.424 mV); a 160 kΩ→100 kΩ feedback
mutation differs 1.818 V. Raw vendor macro execution remains refused.

At 10 frequencies and three loads, 21/30 actual AC observations
meet the existing 0.1 dB / 2° limits. All three 20, 40 and 60 kHz
load cases fail the phase threshold (nine retained refusals, worst
6.389°). No relaxation of the limit or full audio-band qualification
is asserted. [Receipt](../../database/source-revision-audits/len-vcf4p-output-525.json).
No internal SSI2140 waveform, input buffer or physical output claim.

## Input coupling and DC return refusal (checkpoint 526)

The exact schematic connects R1 (100 kΩ) on the source side of C7
(10 µF); the U2D noninverting pin on the other side has no explicit
external DC return. The [isolated translated TL074 diagnostic](../../scripts/check_len_vcf4p_input_bias.py)
retains the literal first-cell passive divider, forces cell-3 output
to 0 V and leaves Q VCA input loading unmodeled. At −1, 0 and +1 V
input DC the actual nominal macro operating point settles to about
−10.464 V at the follower output, refusing the centered-output
10 mV criterion in all three cases. An explicitly non-source,
separate 1 MΩ return diagnostic centers the same test to about
−31.1 µV in all three cases. It is not a source repair or a
recommendation to silently insert a resistor. Real board leakage,
input bias, startup history and unknown assembly must be measured;
the original input buffer is not qualified. [Receipt](../../database/source-revision-audits/len-vcf4p-input-bias-526.json).

## Actual passive four-cell resistive network (checkpoint 527)

The [forced-port resistor diagnostic](../../scripts/check_len_vcf4p_passive_cells.py)
constructs exact source divider, Q VCA noninverting divider, four
10 kΩ input/feedback paths and 200 Ω return resistors. Four explicit
sets of independent forced cell outputs and input-buffer voltages,
and three explicit Q-output current injection alternatives
(−50, 0, +50 µA), exercise all six passive nodes. All twelve
actual ngspice points / 72 node observations agree with independent
nodal matrix equations to within 1e−10 V, worst 2.78e−17 V.
A wrong cell-D 200 Ω→2 kΩ return changes a node by 12.36 mV
and is refused. These are authored forced ports; no actual cell
input impedance, active gm, resonance output current or dynamics
is inferred. [Receipt](../../database/source-revision-audits/len-vcf4p-passive-cells-527.json).

## Actual forced cutoff and Q control pocket (checkpoint 528)

The [control-stage diagnostic](../../scripts/check_len_vcf4p_control.py)
uses the exact TL074/TL072 translated macro instances with the
original pot splits, cutoff and Q summers, trim resistors, and
20 kΩ Q driver into an explicit ground-referenced input. The
TEMPCO pin is replaced only in this diagnostic by 830 Ω, 890 Ω
or powered approximate 1 kΩ resistive boundaries. Four synthetic
control cases, two source impedances and three resistor values give
24 tests / 120 observations. All agree with independent linear
circuit equations under 20 mV / 1 µA thresholds. However, six
cases exceed the documented negative EXPO range and another six
drive negative Q current, so only 12/24 satisfy both the
linear and manufacturer nominal port screens. Altering R31 from
33 kΩ to 27 kΩ changes the actual EXPO observation by 22.98 mV
and is refused. [Receipt](../../database/source-revision-audits/len-vcf4p-control-528.json).
No actual thermal, Q port, cutoff, resonance or whole-device
qualification. Retain the port-range refusals without clipping or
relabeling the input scenarios.

## Conditional documented fixed-gm cell equations (checkpoint 529)

The primary manufacturer document describes the inverting
transconductance cell, integrating capacitor and buffered output,
and gives 160/215/270 µS min/typ/max at zero EXPO control.
A strictly conditional [equation diagnostic](../../scripts/check_len_vcf4p_ideal_gm.py)
instantiates those fixed gm values using ideal controlled currents
and isolated unity buffers, with the exact source 1 nF capacitors,
passive input/feedback networks and Q output forced to zero.
It is not a proprietary SSI2140 model or inferred voltage→gm law.
Actual ngspice complex cell outputs are independently compared
to a directly assembled nodal matrix at ten frequencies from 20 Hz
to 60 kHz. All 120 observations agree within 1e−8 absolute complex
error, worst 8.51e−17. Doubling the second-cell capacitor changes
a complex output by 0.02395 and is refused. [Receipt](../../database/source-revision-audits/len-vcf4p-ideal-gm-529.json).
No actual thermal, input loading, Q leakage, overload, response or
self-oscillation is certified.

## Conditional documented ideal Q feedback and poles (checkpoint 530)

The [conditional feedback diagnostic](../../scripts/check_len_vcf4p_ideal_q.py)
extends the CP529 ideal-cell equations using the primary manufacturer
nominal Q VCA constant 30 µS/µA and its documented 16 kΩ/1 kΩ
internal output-to-inverting-input divider. It is deliberately
restricted to fixed gm, ideal buffers and a linear ideal current
output. Source compensation divider R3/R4 is retained. Independent
elimination of the six passive resistor nodes produces a four-state
pole matrix. Fifteen stable conditional cases give 600 actual
ngspice AC comparisons, all within 1e−8 complex error (worst
5.1e−15). Nine conditional unstable cases (250, 300, 500 µA
across three fixed gm values) are refused before AC measurement;
they are not evidence of actual autonomous oscillation. Conditional
pole crossing is about 226.747 µA, not a substitute for the
manufacturer's typical 222 µA application estimate or an actual
measured oscillation threshold. Wrong feedback polarity produces a
0.024 complex difference and is refused. [Receipt](../../database/source-revision-audits/len-vcf4p-ideal-q-530.json).
No actual SSI2140 chip model, nonlinear limiting, frequency drift,
or physically measured resonance.

## Author-backed R31 revision comparison (checkpoint 532)

The upstream [change c8e5acb, #47](https://github.com/Len42/Synth/commit/c8e5acbb14fe52fd78cfb99738d86c90d62429c7)
explicitly changed R31 for improved frequency-CV tracking. GitHub
ancestry reports the current pinned source is 34 commits ahead, with
that change as merge base; the revised root, panel/power, BOM and
PCB blobs match the currently pinned assets. Four parent-revision
assets were independently verified by Git blob and SHA-256. Fresh
parent/current schematic XML, BOM and PCB each confirm 47 kΩ→33 kΩ
and identical R31 contacts. This establishes the intentional nominal
33 kΩ, not a typo to repair toward an application example.

The [paired isolated diagnostic](../../scripts/check_len_vcf4p_r31_history.py)
uses the CP528 control deck and substitutes only the historical
R31 47 kΩ, not the entire older board. All 24 historical ideal-linear
control cases agree with the independent divider; the current
33 kΩ retains 12 nominal-port-eligible cases and historical 47 kΩ
also has 12 on the same stimuli. The actual conditional EXPO
magnitude ratio current/historical spans 1.32558–1.39074.
No actual octave tracking, installed value, thermal compensation
or physical calibration inferred. The other 27 kΩ synthetic guard
and original C7 bias refusal remain separate. [Receipt](../../database/source-revision-audits/len-vcf4p-r31-history-532.json).
