# Len Popp Switches — pinned source review

Author's [Switches](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Switches)
describes four soft-muted JFET channels with illuminated pushbuttons,
normalled inputs, a +5 V rail in addition to ±12 V and a negative-signal
cutoff observation. These are authored descriptions, not independently
verified circuit behavior. Source CC BY 4.0 per pinned README; no original
CAD/artwork redistributed.

## Checkpoint 372

Exact root, two reachable child schematics, PCB/project and README,
all six Git blob SHA-1 and SHA-256 identities verified. Native KiCad XML
export has three reachable files without diagnostic: 109 components,
72 nets, 326/326 unique declared contacts represented in literal
inventory. Strict hierarchy and board comparator both refuse
"Missing or duplicate declared unit pins." Eleven literal pinless
components, four anonymous non-plated mounting holes (H2/H4/H7/H9);
no anonymous plated pads observed. No broad exclusion, source
certification, DSP or physical claim. Original DRC and exact
switch/control model evidence remain required.

## Checkpoint 374

Actual original board DRC via KiCad 10.0.8, unchanged input files:
exit 5, 126 general violations (two courtyard errors, 124 warnings),
16 unconnected errors (four rail/ground and 12 LED/mute/switch nets),
102 schematic parity warnings. Preserve original ignored-check list
and exact reported nets; no repair, assumed connector continuity or
waiver. Original CAD board is split across boards and author describes
interconnections, but these measurements do not establish installed
bridge continuity or physical fidelity.

## Checkpoint 375

Complete literal 109-component / 326-contact ledger independently
reviewed: four input buffers and four closed-feedback output buffers
(TL074BCN), 2N3906TAR PNP level interfaces, paired J109-D26Z shunts per
channel with two 10 k resistive series stages, 240 k/100 n mute RC,
SN74HCS74DR exact inverted-output feedback and preset/clock pins,
D6RLBUF1 LFS labelled switch/LED contacts, jack normals GND→IN1→IN2→IN3
and two ten-contact mating connectors. Four NPTH declarations separate.
Eight changed contact controls refused (normal, JFET gate/drain,
logic feedback, mute RC, output feedback, button, mating).
Manufacturer-specific device transfer, digital timing, installed
copper and the physical device remain unqualified. No ideal closed
switch, guessed JFET model or assumed installed board connection.

## Checkpoint 376

Actual isolated 240 k / 100 n mute RC for each verified identical
channel. Four fixed ideal collector-boundary decks, six frequencies
each, 24/24 complex observations agree with independent 1/(1+jωRC),
maximum 1.15e-16 V. Both wrong R and wrong C controls refused.
The 24 ms isolated time constant is not an observed mute time,
gate load, actual PNP collector, JFET transfer or click-free switching.
Exact semiconductor and logic model qualification still required.

## Checkpoint 377

All 16 fixed jack populations, four explicit source-driver choices,
two source impedances and three AC frequencies: 128 actual ngspice
passive input-load cases, 1,536/1,536 complex node observations agree
with independent normal-group parallel resistance equations, maximum
1.12e-16 V. Wrong channel-3 normal to ground rejected (0.961538 V
error). No actual jack switching/contact resistance, opamp input load,
JFET model, control circuit, DSP or hardware qualification.

## Checkpoint 378

Exact [TI SN74HCS74 product](https://www.ti.com/product/SN74HCS74)
behavioral model SCEM774 downloaded from the manufacturer, archive and
CIR member SHA-256 pinned, exact Data/CLK/CLR/PRE/Q/Q_N/VCC/GND interface.
Original one-unit inverted-output-feedback 5 V toggle transient
attempt in ngspice refused: isolated worker returned nonzero because
the requested trace was absent. Do not infer the specific cause from
that diagnostic alone. No invented replacement, translation,
redistribution of vendor model, toggle timing or complete-device claim.

## Checkpoint 380

Captured actual ngspice 44.2 diagnostic callback categories from the
original isolated TI logic test. Default inline execution reported
seven model-type mismatches and a missing code-model definition.
The documented [ngspice PSpice compatibility modes](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf#page=370)
(`ps` for included vendor library and `psa` for whole inline deck)
remove the seven type mismatch warnings but all three attempts
still refuse at a missing code-model definition, circuit not parsed,
and absent output vector. No trace, no source substitution or
manual vendor model translation. These are actual observed tool
refusals, not proof that the device model is physically invalid.

## Checkpoint 381

Exact onsemi [J109-D26Z datasheet](https://www.onsemi.com/download/data-sheet/pdf/j109-d.pdf)
and [2N3906TAR datasheet](https://www.onsemi.com/download/data-sheet/pdf/2n3906-d.pdf)
ordering/pin evidence; manufacturer PDFs pinned and not redistributed.
Reviewed J109 TO-92 leadformed page 1 (D/S/G) and previously reviewed
2N3906 E/B/C. All 36 numbered pads of 8 JFET and 4 PNP footprints
match exact original XML nets and local footprint geometry. This is
not physical insertion orientation, copper continuity or assembly proof.
Manufacturer technical model index filters for J109 and 2N3906T
were accessed and pinned; no exact downloadable model obtained,
not a proof of model absence. Retain the original semiconductor and
logic refusals; do not substitute generic models.

## Checkpoint 382

Actual finite translated TL074 input buffers at explicit ±12 V,
16 jack states × 4 drivers × 2 source and 2 explicit load resistances,
six frequencies and eight nodes. 12,288 complex comparisons to the
independently derived ideal normal-group load and unity followers:
active jack 1,176/1,176 pass, active output 588/1,176 pass and
588 refusals retained (worst finite phase 0.337471 degrees).
All 9,936 idle comparisons pass. The explicit bench loads are not
the actual J109 stages and four independent macro instances do not
establish shared-package behavior or original vendor-model qualification.

## Checkpoint 383

Actual isolated translated TL074 output remote-feedback branch at
explicit source and load resistances. Four identical authored channel
branches × two source and two load choices × six frequencies × two
nodes = 192 comparisons. Independent ideal target 1 at jack and
1+1k/Rload at internal opamp output; each node 48/96 passes and 48
refusals retained, worst phase 0.370719 degrees. Incorrectly moving
feedback ahead of the original 1 k output resistor refuses all six
control points. JFET source/load, package interactions, nonlinear
timing and hardware remain unqualified.

## Checkpoint 384

Conditional passive resistor screen only: manufacturer J109 data
specifies maximum on-resistance 12 Ω at VGS=0 and VDS≤0.1 V.
Use two explicit 12 Ω linear shunts with the two authored 10 kΩ
series stages and unloaded output; independent resistance divider
predicts 1.43483254e-6 V/V (−116.864 dB), actual ngspice 12/12
frequency/channel observations pass, wrong-shunt control refuses.
This is not measured JFET operation, an actual mute-depth claim,
pulsed transition, DC gate current, off-state transfer or full model.
No semiconductor model is invented.

## Checkpoint 385

Attributed current strict hierarchy refusal per component on fresh exact
native exports from Switches and Filter2. Switches rejects precisely A1
(excluded Cable_Eurorack_16) and H3/H8 (excluded, empty-lib standoff alias);
other 106 components account for all 326 declared electrical contacts.
Filter2 rejects precisely H103 (same excluded standoff alias); remaining
75 components account for all 238 contacts. The literal contact counts
remain complete, but strict acceptance/PCB/physical certification does
not follow. No broad pinless waiver or hidden removal of BOM positions.

## Checkpoint 386

Added an explicitly opt-in exact pinned version-E hierarchy diagnostic,
not enabled in the default importer or the board comparator. Two full
normalized XML fingerprints of fresh pinned source exports, with only
source path/date text removed, permit those four exact excluded BOM
positions to contribute a sheet-bound component and zero pins.
All other XML remains bound to the reviewed fingerprint; no arbitrary
reference whitelist or generalized empty-library exception. Actual
Switches 109/326 and Filter2 76/238 coverage passes without deleting
components. Four mutations per source reject (changed net, removed
component, pinless contact, removed exclusion); volatile path/date
only accepted. Default strict refusal, source certification false,
original board DRC/parity and physical limits unchanged.

## Checkpoint 387

Opt-in original board pad metadata comparison, requiring the exact
reviewed hierarchy fingerprint and original board SHA-256, with default
path unchanged. Switches 326 numbered PCB pads match all 326 schematic
contacts with zero differing net labels, values or partitions; four
pinless non-plated mounting positions still appear as unexplained in
the ordinary comparator, so declared-facts match remains false.
Four original NPTH and four padless graphic footprints are retained.
Filter2 opt-in advances to the actual next refusal: anonymous electrical
board pad. Any changed board byte refuses. Original DRC and actual
copper continuity, physical source and DSP qualification remain open.

## Checkpoint 388

Attributed both original comparator residual lists to the four actual
H2/H4/H7/H9 schematic mounting positions with exact value and footprint,
explicit exclude-from-BOM and no declared unit pins; each original PCB
has one anonymous 3.2 mm non-plated circular drilled pad with no net.
The four padless G1/G3/G5/G6 footprints are explicitly board-only
graphics. No general waiver or change to declared-facts match; the
numbered-pad partitions agree but the original copper DRC errors and
physical connector/assembly qualification remain.

## Checkpoint 389

Actual original DRC endpoint attribution: all 32 reported item UUIDs
resolve to original board pads, tracks or zones. All 16 unconnected
net labels have exact authored mating contacts in J10/J12 or J11/J13
(rails in both); MUTE-3 is reported directly between the two matching
connector pads J11.8/J13.8. Other reported endpoints include tracks,
caps, resistors and zones. This explains the connector-related net
population but does not prove which individual copper islands are
completed by installed connectors. All 16 original errors remain,
no DRC waiver or actual assembly/continuity claim.
