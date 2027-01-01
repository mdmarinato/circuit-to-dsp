# BMC054 Stereo Output

- [Original author page](https://www.bartonmusicalcircuits.com/stereoouts/index.html).
- [Original PDF](https://www.bartonmusicalcircuits.com/stereoouts/documentation.pdf), 2018-07-25.
- [Receipt](../../database/source-revision-audits/bmc054-intake-909.json) and [replay](../../scripts/check_bmc054_intake.py).

The stock design has four DC-coupled inputs, loaded level and dual
pan tracks, independent inverting left/right mix busses, DC mono
line outputs, and two AC-coupled headphone branches through 10 Ω
and two opposing-polarity 47 µF capacitors per branch. The source
also describes an eight-input two-board modification; it is not
the stock circuit. The original p2 drawing of HVOL/2 needs review:
the right mixer feed line appears to meet contact 2-3 near a GND
symbol, and contact 2-1 is a visible stub without a clear connection,
although the prose describes both gangs as divider controls. Do
not silently mirror the left branch or infer a physical short.
Actual right volume contact assignment, potentiometer orientation,
and board continuity are unqualified. Original PDF graph/convert
is refused (HTTP 422); the page review is accepted only for review.
No original art or recordings are redistributed.

## Literal visible roles (CP910)

[Receipt](../../database/source-revision-audits/bmc054-visible-connectivity-910.json)
and [replay](../../scripts/check_bmc054_visible_connectivity.py)
inventory 167 visible logical terminal incidences: 26 fixed
resistors, 10 capacitors, 14 potentiometer tracks, both 14-pin
TL074 symbols, two alternative power connectors, and 11 wirepads.
The fixed component counts match the listed BOM. 165 roles can be
assigned at the visible logical boundary; both outer contacts of
HVOL/2 remain unresolved, with its resistor feed independently
labeled at the boundary. A mutation that mirrors the left volume
gang is explicitly refused. The four pan controls have oppositely
wired track-end assignments, while the right headphone volume
contacts are not inferred from that symmetry. Physical jack mapping,
board continuity and full circuit qualification are absent.

## Loaded level track and ideal first inverter (CP911)

[Receipt](../../database/source-revision-audits/bmc054-level-dc-911.json)
and [replay](../../scripts/check_bmc054_level_dc.py) preserve the
drawn 100 kΩ level track loaded through the 100 kΩ inverter input
and 100 kΩ feedback. A conditioned equivalent finite ideal
gain stamp gives 45/45 DC observations for five electrical track
fractions, three source resistances and three voltages at the
100 nV limit. At 5 V, zero source resistance and electrical
midpoint the loaded wiper is 2 V, not the unloaded 2.5 V.
This is a conditional electrical fraction, not the physical
audio taper angle or actual TL074 response.

## Loaded opposing pan tracks (CP912)

[Receipt](../../database/source-revision-audits/bmc054-pan-dc-912.json)
and [replay](../../scripts/check_bmc054_pan_dc.py) impose the channel
buffer voltage and both summing nodes at virtual ground. The
100 kΩ tracks each drive an original 100 kΩ summing resistor.
Nine complementary pairs, three unequal holdout pairs and
three voltages give 36/36 DC comparisons at the 100 nV/100 nA
absolute guard. At the electrical center each loaded gain is
0.4 rather than 0.5; total gain is 0.8, not an assumed linear or
equal-power pan. A same-direction mutation produces a 3.67 V
discrepancy. Actual coupled mechanical tracking, taper and
finite summing-amplifier behavior have not been established.

## Four-input simultaneous dual DC line mix (CP913)

[Receipt](../../database/source-revision-audits/bmc054-line-mix-913.json)
and [replay](../../scripts/check_bmc054_line_mix.py) join the four
loaded level stages, all eight loaded pan tracks, two finite ideal
100 kΩ feedback summing stages and two 1 kΩ line series resistors.
Five fixed profiles, four simultaneous signed input vectors and
three line-load pairs yield 60/60 DC cases, 600 internal/line
observations against an independent Thevenin/KCL solution at
100 nV. Erroneous same-direction pan changes the selected result
by 4.75 V. External bus pads are explicitly unconnected; the
headphone network is outside this zero-output-impedance ideal
line scope. This is the stock four-input path, not the eight-input
modification or real TL074 headroom/drive.

## Fixed four-input stereo line host (CP914)

[Receipt](../../database/source-revision-audits/bmc054-line-vult-914.json)
and [replay](../../scripts/check_bmc054_line_vult.py) compile actual
Vult JS and native C++ with four separate input samples and both
line outputs. Five fixed profiles, 4,096 frames each, yield
5/5 profiles per host and 40,960 scalar observations per host
against independent ngspice DC basis solves. Native maximum
difference is 82.3 nV (2 µV guard); JS uses 100 nV. Partition,
reset, repeat, and native out-of-bound input refusal are checked.
This is stock finite ideal linear line mix only, not actual
TL074 drive, headphone output, plugin or hardware verification.

## Visible left headphone ideal AC only (CP915)

[Receipt](../../database/source-revision-audits/bmc054-left-headphone-ac-915.json)
and [replay](../../scripts/check_bmc054_left_headphone_ac.py) retain
the left 1 kΩ volume feed, 100 kΩ track, finite ideal follower,
10 Ω series resistor and the two opposing-polarity 47 µF
capacitors as two ideal capacitors. Five electrical volume
fractions, five imposed resistive loads and seven frequencies
yield 175/175 three-node AC comparisons at 100 nV/V. The ideal
series capacitance is 23.5 µF, not 47 µF. Neither the floating
center DC bias, capacitor leakage/polarity behavior, actual TL074
headphone drive nor the unresolved right volume network is
qualified.

## Left headphone translated TL074 candidate AC (CP916)

[Receipt](../../database/source-revision-audits/bmc054-left-headphone-candidate-916.json)
and [replay](../../scripts/check_bmc054_left_headphone_candidate.py)
reuse the pinned [TI TL074 candidate model](https://www.ti.com/lit/zip/SLOJ068)
with the previously reviewed linear POLY translation under
forced ±12 V/±15 V rails. 342/350 cases and 1,034/1,050
individual observations pass the established 0.1 dB/2° guard.
The eight refusals are all 16 Ω imposed loads at 20 kHz
with nonzero volume, output phase difference about 2.251°;
wiper checks pass. The AC model is not large-signal drive,
thermal or headphone safety evidence, native POLY engine
qualification, or actual right headphone contact assignment.

## Left headphone candidate phase holdout (CP917)

[Receipt](../../database/source-revision-audits/bmc054-left-headphone-phase-917.json)
and [replay](../../scripts/check_bmc054_left_headphone_phase.py)
retain the eight original phase refusals and measure two new
volume fractions, five imposed load resistances, two forced rail
magnitudes and eight high-frequency holdouts. 116/160 pass at
the unchanged guard; 44 remain refused. The 24 Ω and 32 Ω
imposed resistive loads pass all these holdouts within the
candidate model only. For every row, the ratio of output to
candidate buffer agrees with the ideal passive capacitor/series
resistor transfer within 6.74e-15 V/V, separating the loaded
candidate follower deviation from the passive transfer.
No physical impedance recommendation, large-signal safety,
or actual right volume wiring follows.

## Original PCB placement and offboard jack roles (CP919)

[Receipt](../../database/source-revision-audits/bmc054-pcb-layout-919.json)
and [replay](../../scripts/check_bmc054_pcb_layout.py) review the
original page 4 placement image and written wiring instructions.
The 98 × 40 mm board image shows both quad footprints, all
listed resistor/capacitor footprints, four three-pad level
footprints, four six-pad pan footprints and one six-pad HVOL
footprint. The author describes mono signal tips and the stereo
tip/ring/sleeve roles for HL/HR/0V. The colored omission marks
belong to the alternate eight-input build; the two blue 1 kΩ
positions refer to the separate headphone-level modification.
The image contains pad placement, but no numbered HVOL contacts
or visible copper paths to resolve the right-side ambiguity.
No PCB connectivity or eight-input netlist is inferred.

## Translated candidate stock line AC (CP920)

[Receipt](../../database/source-revision-audits/bmc054-line-candidate-920.json)
and [replay](../../scripts/check_bmc054_line_candidate.py) use six
independent translated TL074 family sections in the stock line path,
forced ±12 V/±15 V rails, three four-input level/pan profiles,
three imposed signed AC vectors, two line loads and seven frequencies.
204/252 cases (1,852/2,016 gain/output observations) pass the established
0.1 dB/2° and null guard; 48 cases remain refused. The original
headphone network is outside this test, the sections do not establish
shared-package coupling, ±12 V remains extrapolative, and native POLY
is not qualified. No physical line or headphone claim.

## Translated candidate stock line DC headroom boundary (CP921)

[Receipt](../../database/source-revision-audits/bmc054-candidate-dc-921.json)
and [replay](../../scripts/check_bmc054_candidate_dc.py) impose
six independent candidate sections, two local rail magnitudes,
five fixed profiles, five signed DC vectors and two line loads.
Of 100 cases, four are refused before simulation because the
ideal internal stage magnitude meets or exceeds the forced rails.
94/96 remaining cases agree within 10 mV; two numerical refusals
remain, worst 1.542 V. This excludes the headphone branch and
cannot establish actual TL074 package swing, current, shared rails,
or board behavior. Neither the rail nor numerical refusal is
reclassified as passed.

## Candidate stock line sum-stage isolation (CP922)

[Receipt](../../database/source-revision-audits/bmc054-candidate-dc-isolation-922.json)
and [replay](../../scripts/check_bmc054_candidate_dc_isolation.py)
isolate the two prior DC numeric refusals by imposing the
previously measured four channel voltages on all sixteen
original pan track pieces and eight summing resistors. The
preceding channel errors in the original are below 80 µV,
while the summing outputs are compressed by more than 1.5 V.
The isolated translated candidate reproduces the bus/mix/line
values within 6.12 µV, but both cases fail the separately
predeclared 1 µV exact-replay guard. This localizes the dominant
deviation without claiming exact replay or changing the two
original numeric and four necessary rail refusals. Actual
physical output swing remains unknown.

## Author-described eight-input alternate line route (CP923)

[Receipt](../../database/source-revision-audits/bmc054-eight-input-line-923.json)
and [replay](../../scripts/check_bmc054_eight_input_line.py) exercise
a separate conditional variant of the documented two-board
modification. The second set of four input stages and eight
pan tracks shares only LBUSS/RBUSS electrical signal nodes
with the stock output pair; its output circuits are omitted
as described by the author. Three profile pairs, four signed
simultaneous drive pairs and three load pairs yield 36/36 DC
cases, 504 node observations against an independent eight-input
KCL reference at 100 nV. Misrouting the second right bus to
left changes a selected measurement by 0.276 V. This is a
conditional ideal line variant, not stock certification or
actual two-board pin/copper/power/ground/headphone qualification.

## Eight-input alternate compiled line path (CP924)

[Receipt](../../database/source-revision-audits/bmc054-eight-input-vult-924.json)
and [replay](../../scripts/check_bmc054_eight_input_vult.py) compile
the distinct CP923 conditional eight-input variant, retaining eight
simultaneous inputs and two independent line outputs. Three fixed
profiles with 4,096 bounded synthetic frames each pass in both
Vult JavaScript and native C++, 24,576 comparisons per host against
independent ngspice DC basis solves. Native maximum difference is
48.0 nV at the unchanged 2 µV guard, JS 100 nV; partition, reset,
replay and input limits are retained. This is not stock hardware,
physical two-board interconnection, or plugin ABI qualification.

## Candidate source-linked potentiometer documents (CP925)

[Receipt](../../database/source-revision-audits/bmc054-pot-documents-925.json)
and [replay](../../scripts/check_bmc054_pot_documents.py) preserve
the two author BOM links and pin current seller-linked Taiwan
Alpha [dual](https://www.taydaelectronics.com/datasheets/files/A-1937.pdf)
and [single](https://www.taydaelectronics.com/datasheets/files/RV16AF-10-17K.pdf)
candidate family documents. Their taper table defines the
unloaded V1-2/V1-3 midpoint at 150° as 10–25% (A) and 40–60%
(B), track tolerance ±20%, and nominal 100 kΩ residual ≤20 Ω.
The drawn LEV input is on contact 1 and ground on 3: under
the candidate ratio convention the unloaded midpoint wiper
relative to ground is 75–90%, not 10–25%. This is conditional
on fitted identity, contact mapping, orientation and test angle.
The dual drawing shows six placement holes but no numbered
physical gang pad mapping to the original board. The current
seller listing is not proof of the installed 2018 orderable,
and the right HVOL contact uncertainty remains.

## Conditional candidate midpoint/track corners (CP926)

[Receipt](../../database/source-revision-audits/bmc054-taper-corners-926.json)
and [replay](../../scripts/check_bmc054_taper_corners.py) apply
the pinned candidate midpoint intervals and nominal 100 kΩ ±20%
track corners to the original loaded level and pan topology.
18/18 level cases and 81/81 independent dual-pan corner cases
agree with ngspice within 100 nV for 1 V imposed inputs.
The conditional loaded level midpoint ranges 0.5422–0.8396 V/V
over the selected corners, while independently selecting the
pan track midpoint ratios and tolerances gives a sum range
0.6211–1.0068 V/V. These are independent diagnostic combinations,
not a measured or guaranteed joint distribution, real mechanical
tracking or fitted component data. No taper curve is interpolated
from one specified midpoint test.

## Original stock power RC conditional boundary (CP927)

[Receipt](../../database/source-revision-audits/bmc054-power-rc-927.json)
and [replay](../../scripts/check_bmc054_power_rc.py) preserve the
drawn 10 Ω feed, 10 µF bulk and two 0.01 µF decoupling capacitors
per rail. Two forced rail magnitudes, each driven rail, three
imposed resistive load states and nine frequencies yield 108/108
independent ngspice RC responses and opposite-rail nulls at the
1e-10 V/V guard. The ideal capacitance per rail totals 10.02 µF.
The resistive loads are imposed, not measured TL074 package
current, power cable, ground continuity, ESR or coupling between
shared supply pins. No physical power qualification is claimed.
