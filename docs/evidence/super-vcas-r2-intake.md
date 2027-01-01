# Super Synthesis VCAs revision 2: original intake

[Author's pinned module](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/VCAs),
by Chris McDowell. Both author README files specify CC0.
The module combines four VCAs and mixer routing; it is not
the separately reviewed Len Popp SSI2164 Quad VCA.

## Checkpoint 628

[Diagnostic](../../scripts/check_super_vcas_intake.py) and
[receipt](../../database/source-revision-audits/super-vcas-intake-628.json)
bind nine original assets by SHA-256 and Git blob identity.
The two author vector PDF pages were visually reviewed
(993/2135 vector objects); actual HTTP graph/convert refuse
422, both review endpoints return needs_review. Actual
native DCH graph/convert refuse 415. No authoritative
native pin/net export is available.

Preserve the author's exact manufacturing file names:
BOM and main Gerber refer to rev2, but the placement CSV
filename refers to rev1. This is not silently treated as
identical manufacturing revisions. No actual native pin
mapping, complete VCA law, installed board, playable DSP
or physical equivalence is qualified.

## Checkpoint 629: manufacturing identity across revision filenames

[Diagnostic](../../scripts/check_super_vcas_manufacturing.py)
and [receipt](../../database/source-revision-audits/super-vcas-manufacturing-629.json)
confirm all 157 designators in the original rev2 BOM
and author-provided rev1-named placement CSV match:
27 root, 65 per two-VCA suffix, no missing or duplicates.
133 bottom and 24 top centroids are within the rev2
GKO rectangle (approximately x=10–68.42 mm,
y=10–111.6 mm). Twelve archive entries pass CRC,
with ten drill-tool diameters. Rename and duplicate controls
are refused. Matching reference identities and geometry
do not establish actual revision equivalence or pad-pin
and copper continuity; the discrepancy is retained.

## Checkpoint 630: partial visual source and BOM cross-review

[Diagnostic](../../scripts/check_super_vcas_visual_boundary.py) and
[receipt](../../database/source-revision-audits/super-vcas-visual-630.json)
bind the manually inspected two-page PDF, original BOM and
previously pinned Coolaudio V2164 family pin table. The explicit
page-one R1 label is **2 kΩ**, but the original BOM lists **1 kΩ**.
Neither is substituted for the other; actual installed R1 remains
unknown. Page two draws D5 and D9 while the BOM marks both
instances of each DNP; do not treat them as populated.

The diagram's three root mixer paths each have a 100 kΩ input,
100 kΩ feedback, and 30 kΩ output connection. The top LMIX and
bottom RNORM are visibly unconnected. Unprinted resistor designators
and the physical hierarchy suffix mapping remain unknown. The
template LMIX/RMIX nodes are TIA inverting inputs, not buffer outputs.
All sixteen visible V2164 signal/control/supply pin roles agree with
the candidate family table; this is not a manufacturer or package
identification, installed board proof or a native pin/net export.
Jack symbol pins 2/1/3 are tip/normal/ground on the drawing,
not proof of actual footprint mapping.

Negative controls reject silent R1 correction, population of DNP
parts and a swapped VCA current input/output role. No DSP or
physical qualification changes.

## Checkpoint 631: forced positive reference budget

[Diagnostic](../../scripts/check_super_vcas_reference_budget.py)
and [receipt](../../database/source-revision-audits/super-vcas-reference-budget-631.json)
compare both R1 alternatives with the 10 kΩ/10 kΩ divider.
Actual ngspice DC agrees with independent KCL for all 90
forced cases (worst error 8.89e-16), including low rail
and hypothetical reference-pin sink perturbations. Only
57/90 have positive residual shunt sink current: 30/45
at 1 kΩ and 27/45 at 2 kΩ. At forced 12 V post-protection
and 5 V reference with zero pin sink, the residual is
6.75 mA versus 3.25 mA respectively. An incorrect 20 kΩ
R5 is detected. These are conditional current budgets, not
CJ431 regulation or rated-current qualification. The
actual diode drop, CJ431 reference-pin current, installed R1,
TL072 buffer and negative reference remain unqualified.

## Checkpoint 632: conditional four-lane normalled mixer

[Diagnostic](../../scripts/check_super_vcas_mixer_routing.py)
and [receipt](../../database/source-revision-audits/super-vcas-mixer-routing-632.json)
exercise all eight three-switch states using the visibly drawn
30 kΩ TIAs, 1 kΩ jack series resistors, root 100 kΩ inverting
stages and 30 kΩ routing resistors. All 64 actual ngspice DC
cases agree with independent ideal KCL (11 observations per
case; worst 0.455 µV, 2 µV limit). The amplifiers have a
hypothetical finite gain, the currents are forced rather than
actual VCA outputs, and the inserted-jack loads are explicit
10 kΩ/100 kΩ hypotheses.

The [author's product description](https://www.supersynthesis.com/products/vcas)
describes one four-way output or two paired outputs. Four
first-pair isolated-injection checks agree with that routing:
the last output carries the first pair with no intermediate
break, but is exactly zero when the second output is patched
under the conditional symbol switch assumption. A wrong
continued carry produces -1.3235 V and an incorrect 60 kΩ
routing resistor is also detected. This validates the stated
routing conditional on the source symbol mapping, not the
physical switch, native hierarchy suffix, TL074 or V2164 laws.

## Checkpoint 633: exact author-archived control and jack documents

[Diagnostic](../../scripts/check_super_vcas_parts.py) and
[receipt](../../database/source-revision-audits/super-vcas-parts-633.json)
bind 20 original BOM identities (four sliders, four rotary
controls, twelve jacks) to three exact author-archived primary
part PDFs. The Bourns April 2021 PTA document and its
[August 2025 manufacturer revision](https://www.bourns.com/docs/product-datasheets/pta.pdf)
agree on the order-code interpretation: 10 kΩ, B linear,
20 mm travel, 15 mm lever, single gang, no detent, ±20%
standard resistance tolerance for this value. The residual
wording is retained without guessing the actual end resistance
or physical orientation. The original Hong Yuan mechanical
drawing shows 280° rotation and wiper pin 2; the 10 kΩ is
from the BOM, not an electrical taper or tolerance declaration
in that drawing.

The author-archived WQP drawing's switch contact pair is 2/3,
whereas the source PDF uses 1/2 and ground 3. This preserves
the physical remap blocker from the other original module,
not a claim that the intended mixer is incorrect. Different
slider taper, rotary nominal resistance, and jack orderable
controls are refused. Third-party PDFs are not redistributed.

## Checkpoint 634: loaded slider and required current balance

[Diagnostic](../../scripts/check_super_vcas_slider_cv.py)
and [receipt](../../database/source-revision-audits/super-vcas-slider-cv-634.json)
force the ±5 V references, panel CV and virtual-ground nodes.
Actual ngspice confirms all 45 passive cases using the
10 kΩ slider ±20% total-resistance alternatives, R15/R16/R17
100 kΩ and R20 10 MΩ (and their other-lane counterparts).
The slider midpoint is 2.439 V instead of an unloaded
2.5 V. A wrong 10 kΩ R16 is detected.

A separately calculated ideal positive VCA current multiplier
needed to cancel the forced −50 µA reference cell is in the
candidate manufacturer's nominal gain range for 42/45 cases.
Only 24/45 lie in the portion with a nonnegative nominal
control voltage. This uses the previously pinned V2164 family
−33 mV/dB nominal scale, not a solved nonlinear diode or VCA
control loop. No impossible multiplier is turned into a
valid gain; no physical end resistance, orientation or
complete circuit is qualified.

## Checkpoint 635: conditional input attenuverter

[Diagnostic](../../scripts/check_super_vcas_attenuverter.py)
and [receipt](../../database/source-revision-audits/super-vcas-attenuverter-635.json)
measure the visibly drawn input attenuverter with its exact
nominal BOM 10 kΩ control, 100 kΩ parallel end resistors,
100 kΩ signal/feedback resistors, and 30 kΩ VCA feed.
The compensation branch retains 510 Ω/560 pF. Actual
ngspice DC agrees with independent ideal KCL in 75/75
cases, including ±5 V inputs, five electrical positions,
and explicit source resistance hypotheses of 0/1 kΩ/10 kΩ.
Worst error is 0.122 µV. With a 5 V source and 1 kΩ source
resistance, the amplifier endpoints are −4.464 V and
+4.505 V, with exact numerical zero at the electrical center.
Incorrect 10 kΩ R27 is detected. A hypothetical linear
amplifier and forced virtual-ground VCA input are used.
The rotary's real taper, tolerance, physical position and
actual TL074/V2164 responses remain unqualified.

## Checkpoint 636: translated TL074 and passive VCA-input AC

[Diagnostic](../../scripts/check_super_vcas_attenuverter_ac.py)
and [receipt](../../database/source-revision-audits/super-vcas-attenuverter-ac-636.json)
extend the exact CP635 source boundary using the previously
pinned translated TI TL074 family model and hypothetical
100 Ω/10 kΩ VCA signal-input resistances. Neither is an
assumption about the actual V2164 signal impedance or its
distinct control-port impedance. The source's 510 Ω/560 pF
compensation remains intact, with 30 kΩ feed and no invented
parallel feed capacitor.

84/90 cases (252/270 observations) meet the stipulated
0.1 dB/2° error or separate 1 mV/V center-null bound.
All 18 centered cases meet the absolute null bound (worst
34.1 µV/V). Six cases at 60 kHz refuse; no earlier or lower
frequency criterion is relaxed. Replacing original 510 Ω
with manufacturer example 500 Ω is distinguishable even
under the candidate model (195 µV/V). No actual TL074PW
grade, V2164 input impedance or whole-circuit fidelity is
qualified.
