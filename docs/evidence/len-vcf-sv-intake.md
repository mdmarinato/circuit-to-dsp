# Len Popp CEM3320 state-variable VCF: original source intake

The [author's notes](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/VCF-SV/README.md)
describe a two-pole CEM3320 module with continuously variable LP/notch/HP
output, separate BP output, cutoff and resonance CV, optional bus CV,
three trim settings and RT1 temperature compensation contacting the chip.
These are author-documented features, not measured transfer or tuning.
The documented self-oscillation is not a simulation observation.

Exact revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`: original root
and reachable PanelPower child, PCB/project, README, BOM and schematic PDF
verified against Git blob identities and SHA-256. Author CC BY 4.0;
no original CAD, artwork or model copied into this repository.

Two reachable native sheets, 83 components, 57 nets and 229 distinct
declared electrical contacts are represented by the literal XML inventory.
Strict same-revision schematic and PCB comparison refuse missing/duplicate
declared unit pin presentation. The unchanged board has four anonymous
NPTH mechanical pads and ten anonymous plated pot pads; no declared net,
but no inferred installed electrical role. RT1 is explicitly excluded
from the board, not omitted from the source. It remains part of the
original circuit and its thermal mounting requires separate evidence.

Original KiCad DRC exit 5: 88 general violations (86 warnings, two errors),
15 unconnected errors and 132 schematic parity warnings. Six original
ignored checks remain unchanged; no waiver or repair was added.

Receipts [CP466](../../database/source-revision-audits/len-vcf-sv-intake-466.json)
and [CP467](../../database/source-revision-audits/len-vcf-sv-drc-467.json).
State **observed_blocked**, not a DSP profile. Next: literal component
and contact ledger including excluded RT1 and calibration controls;
manufacturer CEM3320 model/thermal parameter availability, isolated
passives and exact topology. No substitute generic SVF, thermal behavior,
tuning, oscillation, DSP or physical equivalence is inferred.

## Original part boundary and isolated output diagnostics

CP469 closes the literal 83-component, 229-contact ledger including all
18 original CEM3320 pins, the 15 mating connector pairs, the frequency
and resonance controls, and board-excluded RT1. Seven copied contact
mutations refuse, including a wrong CEM frequency input, a swapped
morph endpoint, and an incorrect thermal-resistor contact.

CP470 reviews the [Curtis-authored original datasheet](https://electricdruid.net/wp-content/uploads/2017/06/CEM3320-VCF.pdf)
linked by the module author and the [Akaneohm-authored LT family data](https://www.thonk.co.uk/wp-content/uploads/2020/03/Akaneohm_Tempco.pdf).
The CEM frequency-scale TCR range is 3000–3600 ppm/°C at its stated
test conditions; the RT1 family nominal code 33 denotes 3300 ppm/°C.
The exact F resistance-tolerance suffix is absent from that family sheet.
No exact CEM3320 SPICE model or physical thermal-contact measurement
was obtained; no internal circuit is reconstructed.

CP471 isolates the original 100 kΩ HP/LP morph pot, 4.7 µF output
coupling capacitors, 1 MΩ input bias and BP 68 kΩ input load. Three
independent ideal drivers stand in for the unqualified chip output
ports, with five fixed wiper fractions, not a guessed knob taper.
All 315 complex observations match the independent equations; the
incorrect coupling capacitor is detected.

CP472 executes the original output topology with a pinned translated
single-channel TI TL072 macro, explicit loads/rails and the same forced
port drives. All 840 AC comparisons pass the diagnostic limits,
including 476 exact-zero observations; largest active errors are
0.000621 dB and 0.834°. Original vendor POLY execution refuses; actual
packaged TL072BCP and CEM port response remain unqualified. These are
isolated output diagnostics, not evidence of filter response, tuning,
self-oscillation, thermal tracking or physical equivalence.

[CP469 topology](../../database/source-revision-audits/len-vcf-sv-topology-469.json),
[CP470 parts](../../database/source-revision-audits/len-vcf-sv-parts-470.json),
[CP471 output passives](../../database/source-revision-audits/len-vcf-sv-output-passive-471.json),
[CP472 translated output](../../database/source-revision-audits/len-vcf-sv-tl072-output-472.json).

## Original CV chain and separate board-contact attribution

CP474 exercises the original panel CV and tune-resistor loading with
three explicit pitch-normal choices, two authored stimuli, five fixed
resistance fractions and two tune trim conditions. All 480 mixed
voltage/current observations match independent equations at virtual
summing ports. The wrong R5 control refuses. Actual jack switches,
pot taper and the CEM control law are not inferred.

CP475 executes the isolated translated TL074 CV summing chain at the
original ±12 V, nominal RT1 = 1 kΩ, explicit 4.7 kΩ scale trim,
unloaded CEM frequency port and a forced 0 V resonance port. Of 60
scenarios, 29 meet the diagnostic limits and 31 refuse: 28 ideal
predictions require beyond-rail outputs; three are within the ideal
rails but the translated macro does not reach them. CP476 preserves
all 31 refusals and separately supplies only the isolated macros
at diagnostic ±15 V (panel and trim remain ±12 V). Eleven of the
31 now pass those diagnostic limits, including all three near-rail
cases. This is a supply headroom attribution, **not** permission to
change the source or evidence of a repaired original circuit.

CP477 compares exact source and board numbered contact partitions
separately from the refused native gate: 227 common unique contacts,
165 exact labels and 62 label differences explained by a bijection
of all 57 common net groups. Nine duplicate same-net numbered pads
and two board-excluded RT1 terminals remain explicit. H12/H13 wire
holes correspond to the two declared RT1 nets; physical connection
is unverified. Five altered controls refuse.

CP478 reruns the unchanged DRC and attributes all 63 original
net-conflict warnings to the 62 literal label differences (RV7.3
duplicate warning), 65 Datasheet-field differences and four padless
logo footprints. Two original footprint-type errors are H12/H13,
with actual through-hole pads and inconsistent metadata. The original
two board outlines have matching J10/J11 pins: all 15 unconnected
labels correspond to these pins, 14 reported track anchors fall in
opposite outline regions, but both GND zone anchors are outside the
rectangular outlines, so their cross-outline attribution remains
unverified. No issue is waived, repaired or relabeled as certified
copper. CP479 independently verifies 58 declared net codes including
zero, 236 numbered physical pad assignments (227 unique), no
unassigned numbered pad and four rejected copied controls. Ten
anonymous plated pads remain unresolved and the original strict
native comparison still refuses.

[CP474 CV passive](../../database/source-revision-audits/len-vcf-sv-cv-passive-474.json),
[CP475 CV macro](../../database/source-revision-audits/len-vcf-sv-cv-tl074-475.json),
[CP476 separate headroom](../../database/source-revision-audits/len-vcf-sv-cv-rail-476.json),
[CP477 board partition](../../database/source-revision-audits/len-vcf-sv-board-partition-477.json),
[CP478 DRC attribution](../../database/source-revision-audits/len-vcf-sv-drc-attribution-478.json),
[CP479 board code integrity](../../database/source-revision-audits/len-vcf-sv-board-codes-479.json).
