# Len Popp SSI2164 Quad VCA: original source intake

The [author's original notes](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/VCA-4/README.md)
describe four exponential VCAs using SSI2164, each with fixed-level
and CV attenuator controls, forward CV normaling and output mix
normaling through subsequent channels. The author describes three
circuit board layers. These are original design claims, not measured
gain curves, normal-contact behavior or a DSP profile.

At revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`, the exact original
root, Controls and Power child, PCB/project, README, BOM and schematic
PDF were verified against pinned Git blob identities and SHA-256.
Author CC BY 4.0; no original CAD, artwork or model copied into this
repository.

Three native sheets, 119 components, 83 nets and 398 distinct declared
contacts are represented. The strict native schematic and original board
comparison refuse missing or duplicate declared unit pin presentation.
Four anonymous NPTH and 17 anonymous plated pads remain unresolved
(not inferred electrical contacts).

Original KiCad DRC exit 5: 124 general violations (123 warnings, one
starved-thermal error), 43 unconnected errors, and 218 schematic parity
warnings, including four duplicate footprints, six extra footprints,
108 field mismatches and 100 net-label conflicts. Six original ignored
checks remain unchanged. No repair or waiver was applied.

Receipts: [CP481 intake](../../database/source-revision-audits/len-vca4-intake-481.json),
[CP482 DRC](../../database/source-revision-audits/len-vca4-drc-482.json).
State **observed_blocked**. Next: exact individual SSI2164 pin and channel
contact ledger, jack normals, passive/CV and amplifier subdomain checks,
original board metadata and actual vendor model availability. No generic
exponential VCA substitution or component/physical certification.

## Literal channel and package boundaries

CP484 completes the 119-component/398-contact literal ledger, all 16
SSI2164 pins, CV and output normals, and three mating groups with
23, 16, and 4 matched pins; the one/eight/zero unused or one-sided
contacts remain explicit. Six copied mutations refuse.

CP485 pins the [manufacturer's SSI2164 datasheet](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf)
(Rev. 3.4, February 2023), pin roles and nominal -33 mV/dB scale,
-100 to +20 dB recommended gain range and series input RC application
values. The conditional estimate of mode current using the example
0.65 V pin bias and the original 12 kΩ resistor is not measured.
No exact SSI2164 SPICE macro or hardware test has been obtained.

CP494 confirms original declared package geometry: 16 same-net
SSI2164 SMD/PTH breakout pairs, 1.27 mm and 2.54 mm pitch, and the
LM4040 TO-92 wide footprint with one anonymous plated pad, abstract
source cathode/anode labels distinct from the physical pin numbering.
No installed orientation or solder continuity is verified.

## Isolated numerical boundaries and retained refusals

CP486 drives independent 50 µA current sources into the original
translated TL074 output normal mixer. 734 of 768 AC observations meet
the diagnostic thresholds; 22 active phase and 12 zero-target residual
observations refuse. CP487 exactly replays those observations, isolating
the local raw and finite normal-input contributions; the idle jack KCL
residual is below 4.3e-25 V for the 12 refusals. Additional stage phase
accumulates along forward normal hops. CP495 fresh disjoint frequencies
and external loads preserve the original limits and all failures:
1,466 of 1,536 observations pass, 70 refuse. CP496 tests simultaneous
four-current tones through actual translated output stages with three
ideal normal masks: all 57,600 sampled lane comparisons meet the
30 mV absolute bound, worst 8.568 mV. Opposite normal masks are detected.
Neither AC nor transient results qualify the physical VCA or jacks.

CP488 measures passive CV/level loading over all 16 explicit normal
masks, two fixed pot settings and two explicit source impedances:
768/768 comparisons pass; the incorrect loading control refuses.
CP489 actual translated control voltage: all 64 cases/256 observations
pass the voltage-only limit, with 48 algebraic nominal gain predictions
outside the manufacturer's range. CP490 uses the original 1 kΩ feed
and the pinned TI LM4040 model, unchanged original execution refused.
A separate fixed-25 °C selected-corner normalization with the actual
reference load yields 12 observed rows, 8 diagnostic passes and four
retained low-corner consistency refusals. Chip control-port loading,
actual temperature tracking and physical reference remain unverified.

CP493 isolates the 49.9 kΩ input and 220 Ω/1.2 nF series snubber with
explicit virtual/finite bench terminations; 168/168 observations
match independent equations. The wrong capacitor is detected.
CP497 only uses CP489 control-voltage observations within the published
nominal gain range. 32 of 64 prior cases refuse before simulation,
the 32 eligible cases produce 96 isolated output diagnostics and
1,152 output comparisons within 10 mV. The SSI2164 is not simulated:
computed nominal-scale current source values are conditional algebra,
not chip gain, clipping behavior, control loading, or a DSP profile.

## Board-contact and DRC attribution

CP491 checks all 398 unique numbered pad identities (414 physical
numbered pad assignments across 83 net groups), 307 exactly matching
labels and 91 renamed contacts via a bijection. There are 36 renamed
net labels, 16 same-net duplicated pads, and two triplicated **padless**
artwork references. Five copied controls refuse; the original strict
board refusal and 21 anonymous pads remain.

CP492 reruns original DRC and binds 41 of 43 unconnected anchors to
distinct source board outlines and corresponding mating signals.
Both GND zone-anchor pairs remain unverified. All 100 parity net label
pairs are represented by the contact partition; 96 warning items bind
to the reported subject pads (87 unique), four item locations do not
bind and remain unresolved. The original starved thermal error at
J13.24/GND, 108 Datasheet-field warnings, six extra padless logos and
four duplicate footprint warnings all remain. No copper certification
or assembly waiver.

Receipts:
[CP484 topology](../../database/source-revision-audits/len-vca4-topology-484.json),
[CP485 manufacturer facts](../../database/source-revision-audits/len-vca4-parts-485.json),
[CP486 output matrix](../../database/source-revision-audits/len-vca4-output-normals-486.json),
[CP487 attribution](../../database/source-revision-audits/len-vca4-output-attribution-487.json),
[CP488 CV loading](../../database/source-revision-audits/len-vca4-cv-panel-488.json),
[CP489 control amps](../../database/source-revision-audits/len-vca4-cv-amplifiers-489.json),
[CP490 reference](../../database/source-revision-audits/len-vca4-reference-loaded-490.json),
[CP491 board partition](../../database/source-revision-audits/len-vca4-board-partition-491.json),
[CP492 DRC attribution](../../database/source-revision-audits/len-vca4-drc-attribution-492.json),
[CP493 input passive](../../database/source-revision-audits/len-vca4-input-passive-493.json),
[CP494 package declaration](../../database/source-revision-audits/len-vca4-package-geometry-494.json),
[CP495 output holdout](../../database/source-revision-audits/len-vca4-output-holdout-495.json),
[CP496 simultaneous current transient](../../database/source-revision-audits/len-vca4-output-transient-496.json),
[CP497 conditional nominal boundary](../../database/source-revision-audits/len-vca4-nominal-boundary-bridge-497.json).
