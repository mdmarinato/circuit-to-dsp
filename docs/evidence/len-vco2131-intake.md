# Len Popp SSI2131 Analog VCO original-source intake

- Source: [VCO-2131 at pinned revision df2c9bce](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/VCO-2131)
- Original licensing: CC BY 4.0 declared by the pinned module README.
  Original CAD, firmware, artwork and proprietary models are not
  redistributed by this diagnostic.
- The author's README explicitly warns that the older OSH Park middle
  board has a nonworking sub-oscillator; do not substitute that board
  for the pinned original or repair its connections by assumption.
  The README describes 10-octave tracking, while the calibration
  narrative reports the author's own 9-octave observation; neither
  is an independent measurement of this board.

Nine exact assets (root, Panel and Power sheets, PCB, project, BOM,
README, calibration notes and schematic PDF) matched the pinned
Git blob SHA-1 and SHA-256 inventory. The [intake script](../../scripts/check_len_vco2131_intake.py)
checks all bytes and exports a fresh, separate KiCad XML from the three
reachable schematic sheets. 111 literal components, 87 nets, and
360/360 declared electrical contacts are represented, with no
missing or undeclared contact keys. The strict native schematic and
PCB matching paths still refuse missing or duplicate declared unit
pins; literal coverage must not override these refusals. Anonymous
board pad inventory retains four NPTH and eleven plated holes with
no net declaration.

[Exact intake receipt](../../database/source-revision-audits/len-vco2131-intake-508.json).

Remaining: original DRC and board partition review, exact SSI2131 pin
roles and available physical model, calibration/temperature/cross-mode
evidence, deterministic output/control network diagnostics and actual
hardware validation. No source-certified, playable or physical 1:1
claim; the registered source remains blocked.

## Original same-revision DRC (checkpoint 509)

The [original DRC diagnostic](../../scripts/check_len_vco2131_drc.py)
uses a fresh temporary exact-source checkout and verifies all original
source bytes after CAD execution. KiCad exit 5 reports 125 general
violations: 108 library footprint warnings, 15 silk edge-clearance
warnings and two starved-thermal errors. It also reports 30
unconnected errors and 208 parity warnings: three duplicate footprint
warnings, ten extra footprints, 89 symbol-field mismatches and 106
net conflicts. Six original ignored checks remain unchanged. These
are unmodified original-board observations, not inferred faults in
a specific assembled board. The [receipt](../../database/source-revision-audits/len-vco2131-drc-509.json)
preserves all refusal gates; no copper certification or board repair.

## Literal signal and connector ledger (checkpoint 510)

The [topology review](../../scripts/check_len_vco2131_topology.py) binds
all 360 electrical contacts, including all 16 SSI2131 and all 14
SN74HCS74 pins. Explicit seams include the pitch current node,
PWM diode clamps, soft-sync capacitor, timing capacitor, hard-sync
grounded pin, flip-flop inverted feedback and triangle-derived clock,
separate output gain/offset networks and power/reference devices.
It retains the R29 display value 270 Ω versus the literal 470 Ω
manufacturer part code, installed value unknown. Four declared
connector comparisons give 7/4, 10/0, 8/3 and 5/5 matched/unused or
one-sided contacts; these are logical pin comparisons, not copper.
Seven altered critical contact controls were all refused.
[Contact ledger receipt](../../database/source-revision-audits/len-vco2131-topology-510.json).
No source repair or claimed oscillator model.

## Primary SSI2131 documentation boundaries (checkpoint 511)

The pinned [manufacturer datasheet Rev. 2.0 January 2021](https://soundsemiconductor.com/downloads/ssi2131datasheet.pdf)
has SHA-256 996c9c19edbc3bc915914c5f3c4aa8ed01ad415c9e05455996c6f6cfa1e8c77b.
The 16-pin connection table matches the [literal source pin roles](../../database/source-revision-audits/len-vco2131-parts-511.json)
and expressly distinguishes ground-referenced pitch and linear current
inputs from the tracking current output, timing capacitor and VREF.
The source grounds hard sync and uses capacitor-coupled soft sync.
The pin table has no sine output or TIME REVERSE pin; stray references
in datasheet prose are not used to invent absent contacts.

The manufacturer's nominal 270 Ω/10 nF bandwidth compensation supports
the original displayed 270 Ω and 10 nF values, not an installed-part
claim; the original R29 part code still identifies 470 Ω. The source
uses the recommended 3.9 nF timing capacitor and a nominal 2.5 V reference.
With ideal ground-referenced inputs, nominal R28 499 kΩ yields about
5.010 µA linear current; R17 100 kΩ yields 10 µA/V pitch current.
The manufacturer's approximate 4.717 scale-current ratio gives
47.17 µA at 10 µA/octave. The source's ideal 47 kΩ plus 0–5 kΩ trim
spans roughly 48.08–53.19 µA from nominal 2.5 V. That difference is an
approximation and an unresolved calibration boundary, not a physical
tracking failure. The internal exponential current is unmeasured;
the published triangle-frequency formula cannot supply it. No fitted
SSI2131 model, installed part or physical qualification.

## Exact numbered board partition (checkpoint 512)

The [original-board diagnostic](../../scripts/check_len_vco2131_board_partition.py)
binds the CP510 literal ledger and CP509 DRC receipts before parsing
pinned PCB bytes. All 360 unique numbered contacts are common, with
260 identical source/board labels and 100 renamed contact labels
(49 renamed net-label pairs). The common contact partition is
bijective across all 87 net groups. All pad code/name assignments
agree with the board's declared net table. The 374 numbered physical
pads include 14 exact U8 same-net duplicates, one SMD and one plated
through-hole per pin in the source-named DIP/SOIC breakout. This does
not prove which package was installed. Four repeated REF** mounting
hole references contain only original anonymous NPTH pads; eleven
anonymous plated pads remain unassigned. Six wrong-board controls
were refused. [Receipt](../../database/source-revision-audits/len-vco2131-board-partition-512.json).
The original strict native refusal, DRC exit 5, and physical/copper
qualification boundaries remain unchanged.

## Original DRC endpoint and parity attribution (checkpoint 513)

The [attribution diagnostic](../../scripts/check_len_vco2131_drc_attribution.py)
repeats exact original DRC in isolated copies, matches the previous
summary, and checks the board's three rectangular outlines. The 30
logical same-net connector contacts (7/10 on first-to-middle and
8/5 on middle-to-back pairs) correspond to the 30 DRC unconnected
items. In 28 reports both endpoint anchors are inside distinct
outlines; two GND zone-anchor pairs cannot be located inside the
outlines. Across independent repetitions, the label/region multiset
is identical while individual representative track descriptions may
vary; both observed descriptions are retained, not assumed immutable.
The 106 parity net conflicts bind to 100 exact distinct source/board
contact identities, including repeated U8 pads, with zero unbound
label pairs or subjects. The actual two F.Cu thermal errors explicitly
identify jack sleeves J4.S and J8.S on GND (one spoke, two required).
These remain local DRC failures, not merely inter-board connectors.
[Receipt](../../database/source-revision-audits/len-vco2131-drc-attribution-513.json).
No waiver, source edits, copper certification or physical mating
claim.

## Isolated forced original output DC pockets (checkpoint 514)

The [forced output-stage diagnostic](../../scripts/check_len_vco2131_output_dc.py)
uses exact literal TL074 stage roles, source resistors and 1 kΩ output
series loads, the pinned TI macro translated to linear dependent-source
syntax, and ideal 2.5 V reference/±12 V rails. Independent forced
unipolar drives cover 0–2.5 V for the saw, triangle and pulse channels
and 0–5 V for the sub-oscillator channel. The ideal source-network
transfer is inversion with offset +5 V (gain −4 for the three SSI2131
outputs and −2 for the forced logic output), multiplied by the external
load divider. All 1,212 DC observations across three loads and four
outputs agree within the 10 mV diagnostic threshold; worst deviation
0.195 mV. Actual wrong saw feedback resistance mutation is detected.
[Receipt](../../database/source-revision-audits/len-vco2131-output-dc-514.json).
Neither chip output nor logic thresholds, reference loading, dynamic
response or complete hardware equivalence are certified.

## Forced small-signal output AC (checkpoint 515)

The [isolated output AC diagnostic](../../scripts/check_len_vco2131_output_ac.py)
uses the same independent forced-port topology, offset, ideal reference
and rails as CP514. The raw vendor macro execution is refused; the
pinned translated TL074 produces actual finite-bandwidth AC responses
at ten frequencies from 20 Hz to 60 kHz. Under the pre-existing
0.1 dB / 2° complex-response limits, all 96 observations at 20 Hz
through 20 kHz pass across four outputs and three loads. All 24
separate 40/60 kHz observations fail the phase limit, with worst
phase error 5.067° and maximum magnitude error 0.027 dB. These
failures are retained; no claim of a full-bandwidth ideal output.
[Receipt](../../database/source-revision-audits/len-vco2131-output-ac-515.json).
Neither internal SSI2131 waveforms nor SN74HCS74 output behavior
are simulated by this forced-port circuit.

## Forced exponential-input pitch current pocket (checkpoint 516)

The [pitch-control current diagnostic](../../scripts/check_len_vco2131_pitch_current.py)
binds the original five TL074 voltage followers, octave switch
divider, coarse/fine/modulation fixed resistor splits, pitch trim
and source resistor network. It forces the SSI2131 exponential
current input to ideal zero volts, and explicitly omits the
unknown HF TRACK current branch. Four independent synthetic control
settings, three octave positions and two source impedances yield
24 actual translated-macro cases and 168 voltage/current observations,
all within 5 mV / 0.2 µA of independent resistor-network equations.
Worst voltage error 0.151 mV, worst current error 3.051 nA.
Actually changing the pitch resistor from 100 kΩ to 125 kΩ shifts
current by approximately 10.000 µA and is refused. The ideal 2.5 V
reference, fixed resistance fractions and zero-voltage input
remain authored boundaries, not installed taper, actual SSI2131
current, oscillator frequency or complete calibration evidence.
[Receipt](../../database/source-revision-audits/len-vco2131-pitch-current-516.json).

## Exact vendor reference and sub-oscillator model availability (checkpoint 517)

TI's [LM4040 product](https://www.ti.com/product/LM4040) lists the
exact source part-family LM4040C25 transient PSpice and TINA model
archives (SLOM256 and SLOM290); both contain encrypted library
members. These were identified by exact archive/member hashes and
left unexecuted; no decryption or substitute part model.

TI's [SN74HCS74 product](https://www.ti.com/product/SN74HCS74) provides
a readable behavioral SPICE model (SCEM774). A small isolated
conditional B-lane feedback/startup test attempts the unchanged
vendor text in native ngspice and its PSpice compatibility mode.
Both executions refuse a required threshold-table transfer model
and produce no circuit or trace. The startup clear stimulus is
an authored diagnostic, not the original fixed-high clear/preset
wiring. The [receipt](../../database/source-revision-audits/len-vco2131-vendor-availability-517.json)
pins both TI primary datasheets and all three exact public archives.
No encrypted model bypass, no vendor source redistributed, no
inferred measured logic or reference transfer.
