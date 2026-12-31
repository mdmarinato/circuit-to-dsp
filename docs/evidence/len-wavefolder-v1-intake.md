# Len Popp historical two-channel Wavefolder v1

## Exact source, separate from V2 (checkpoint 579)

The [original Wavefolder-v1 folder](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Wavefolder-v1)
is a distinct historical source design in the established
Len Popp revision. The item README licenses it CC BY 4.0,
identifies KiCad 6.0.0, describes two folding channels and the
original normalled first output to second input arrangement.
It specifies input attenuators rather than dedicated CV inputs,
and the Delptronics MCS external assembly; the PCB is only a
component placement guide, not a complete fabricated board.
This record does not replace the separate V2 case.

[Diagnostic](../../scripts/check_len_wavefolder_v1_intake.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-intake-579.json)
verify seven exact original assets (source, PCB guide, project,
BOM, README, schematic/guide PDFs) by Git blob SHA-1 and SHA-256.
Actual KiCad 10.0.8 exports one native flat sheet, 62 component
references, 77 nets and 206 numbered contacts, all 206 declared
unit contacts represented. Flat strict schematic inventory succeeds,
with 103 placed symbol blocks and no unresolved reference property.
H1 (external construction-set board) is explicitly board-excluded.
The strict PCB comparison refuses anonymous electrical pads;
the original four anonymous plated mounting pads on RV6/RV8
are recorded without assuming their electrical connectivity.
No board, actual normal contacts, folding response, playable DSP
or physical equivalence is certified; register as **blocked**.

## Original common placement-guide pad partitions (checkpoint 580)

[Diagnostic](../../scripts/check_len_wavefolder_v1_board.py) and
[receipt](../../database/source-revision-audits/len-wavefolder-v1-board-580.json).
The exact original PCB guide has 78 net codes including zero,
61 footprint references, 206 unique numbered pads, and four
anonymous plated RV6/RV8 pads. All 206 common numbered contacts
form a bijection across all 77 source and board partitions;
90 literal names match and 116 are renamed without partition
split/merge. No numbered pads are missing or extra, H1 is
explicitly board-excluded, and all common footprint values match.
Wrong Q1 connection and missing header contact controls are
refused. This is pad metadata on the original component
placement guide, not actual construction-set copper or
mating continuity; the default strict gate is unchanged.

## Original project DRC and schematic parity (checkpoint 581)

[Diagnostic](../../scripts/check_len_wavefolder_v1_drc.py) and
[receipt](../../database/source-revision-audits/len-wavefolder-v1-drc-581.json).
Native unchanged KiCad 10.0.8 DRC/parity exits 5, with 126
general warnings (61 footprint-library, 65 silk-edge clearance),
19 unconnected errors and 176 parity warnings (60 footprint
symbol field mismatches, 116 net conflicts). Five unconnected
reports name GND and fourteen name front-header net labels.
Original ignored check settings are enumerated, not changed.
No waiver or physical continuity is inferred from the
CP580 matched numbered metadata.

## Original DRC endpoint attribution (checkpoint 582)

[Diagnostic](../../scripts/check_len_wavefolder_v1_drc_attribution.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-drc-attribution-582.json).
The exact original two placement outlines distinguish the front
and component areas. Eighteen of nineteen unconnected reports
are within the front area itself: all fourteen non-GND reports
are exact same-net numbered J10-to-control/jack pad endpoints;
four GND reports also stay within the front area. One GND
report crosses areas. They are **not** all inter-board mating
errors, and the external Delptronics control-board traces are
not verified. Two semantic DRC repetitions agree. All 116 parity
net warning subjects are exact source-to-board label changes
already captured in CP580; the 60 remaining parity warnings are
Datasheet fields. No DRC waiver, soldered continuity, external
assembly or physical source certification.

## Exact literal two-channel folding topology (checkpoint 583)

[Diagnostic](../../scripts/check_len_wavefolder_v1_topology.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-topology-583.json)
conserve 62 references and 206 literal numbered contacts. Original
channel 1 pairs Q1/Q2 then Q5/Q6; channel 2 pairs Q3/Q4 then
Q7/Q8, with identical specified resistor/capacitor networks.
Exact transistor E/B/C pin names and manufacturers, first
non-inverting TL074 feedback 18 kΩ/100 kΩ (ideal gain 1.18),
interstage inverting 120 kΩ/10 kΩ (−12), 680 nF coupling and
27 kΩ/68 kΩ base divider, final TL072 inverting 200 kΩ/10 kΩ
(−20) plus 10 µF output branches are literally verified.

The original same-number front/back header declarations
conditionally support J5's input normalization to GND and
J7's input normalization to OUT-1, with RV6/RV8 100 kΩ LIN
attenuator BOM entries. These are documentary routes, not actual
soldered or closed switch contact evidence. Wrong normal, BJT
base, first amplifier feedback and output capacitor mutations
are each refused. The nonlinear transistor path still needs
actual model or hardware evidence; no fold behavior is invented.

## Exact historical v1 transistor parts and pad geometry (checkpoint 584)

[Diagnostic](../../scripts/check_len_wavefolder_v1_bjt_evidence.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-bjt-evidence-584.json).
The original V1 schematic identifies the same four onsemi/Fairchild
2N3906TAR and four Central Semiconductor 2N3904 PBFREE orderables
as the separately studied V2. Reuse the exact previously pinned
manufacturer PDFs, model-search page captures and CP350 receipt,
not an assumed different manufacturer or die. The v1 source
links its Central NPN to the onsemi datasheet, retaining that
documentary manufacturer conflict. All 24 numbered v1 pad
contacts agree with their exact source/board partition counterparts;
pin 1 rectangular at (0,0), pins 2/3 circular at (2.54,0)/(5.08,0)
mm, and the flat-side line are individually verified.
Prior part-specific model search did not obtain exact packaged
models; the Central candidate was bare die and deliberately
unused. This is a historical search observation, not current
proof that no model exists. Actual assembly orientation and
real nonlinear device behavior remain unqualified; no model
substitution, physical claim or folding DSP promotion.

## Original input attenuator and conditional preamplifier (checkpoint 585)

[Diagnostic](../../scripts/check_len_wavefolder_v1_input.py) and
[receipt](../../database/source-revision-audits/len-wavefolder-v1-input-585.json)
use the exact 499 kΩ input resistor, 100 kΩ LIN attenuator,
conditional same-number panel header, and first TL074
non-inverting 18 kΩ/100 kΩ feedback on either identical
source channel. Maximum ideal wiper ratio is 100/599 and
nominal gain 1.18 after that attenuation. Five electrical
resistance fractions (explicit ideal endpoint shorts), three
declared loads in place of unqualified real transistor base loading,
and nine frequencies yield 270/270 actual translated TL074
complex observations within 0.1 dB/2° or the separate 1 µV
zero target limit. All 54 zero targets are exactly zero in
this diagnostic. Nonzero max 0.000488 dB and 1.197°.
No real pot angle, physical panel mating, BJT base current
or fold signal behavior is certified.

## Original folded collector conditional DC transfer (checkpoint 586)

[Diagnostic](../../scripts/check_len_wavefolder_v1_collector_dc.py) and
[receipt](../../database/source-revision-audits/len-wavefolder-v1-collector-dc-586.json)
retain the exact 10 kΩ collector-to-summing resistors, 120 kΩ
first / 200 kΩ second feedback and original downstream coupling.
Actual translated TL074/TL072 macromodels were driven by explicitly
forced collector currents from −60 to +60 µA. Twelve qualified
points agree with independent current/resistance KCL within 55 µV;
both second-stage ±60 µA points are retained refusals (ideal ±12 V
outside the declared ±8 V linear guard). Doubling the first feedback
resistor changes the comparison by 2.39996 V. No transistor current
is generated or inferred, and no nonlinear folding or physical
equivalence is certified.

## Actual translated interstage AC boundary (checkpoint 587)

[Diagnostic](../../scripts/check_len_wavefolder_v1_interstage_ac.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-interstage-587.json)
retain the original 120 kΩ/10 kΩ TL074 stage, 680 nF coupling,
27 kΩ series and 68 kΩ base return. The collector voltage is
explicitly forced; base loading has four declared alternatives,
including no additional resistance. Forty of 72 complex
observations pass the unchanged 0.1 dB/2° limits. All 32
observations at 10/20/40/60 kHz refuse, with worst 0.2022 dB
and 12.845°. The doubled capacitor counterexample differs
by 0.613 V. Real BJT voltage/current loading and nonlinear
fold behavior remain unknown.

## Actual translated final output AC boundary (checkpoint 588)

[Diagnostic](../../scripts/check_len_wavefolder_v1_output_ac.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-output-588.json)
retain the original TL072 final inversion 200 kΩ/10 kΩ,
1 kΩ series, 10 µF coupling and 100 kΩ jack return. The
collector voltage is imposed; four declared jack loading
conditions keep the original DC return in every case.
Forty of 72 complex observations satisfy 0.1 dB/2°;
all 32 observations at 10/20/40/60 kHz are refusals
(worst 0.5351 dB/20.433°). The doubled-capacitor control
differs 0.7098 V at 20 Hz. No actual transistor, capacitor
ESR, physical jack contact, or whole folded transfer is certified.

## Conditional normal and inserted-plug boundary (checkpoint 589)

[Diagnostic](../../scripts/check_len_wavefolder_v1_normals.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-normals-589.json)
use the original J5 ground normal, J7 OUT-1 normal and
same-number documentary header mapping; plugged and
unplugged are explicit ideal switch states, not measured
contacts. The source at OUT-1 is imposed with 1 kΩ/10 kΩ
explicit impedance and the original 100 kΩ return; the
external input is independently excited. At a fixed 50%
electrical attenuator fraction all 432 translated TL074/
passive observations pass, including 270 exact zero
targets; nonzero phase error is at most 1.181°.
Grounding the second normal instead of selecting OUT-1
differs by 97.36 mV. No real fold output, panel mating,
switch resistance or insertion transient is qualified.

## Original emitter-resistor and rail current closure (checkpoint 590)

[Diagnostic](../../scripts/check_len_wavefolder_v1_emitter_ports.py)
and [receipt](../../database/source-revision-audits/len-wavefolder-v1-emitter-590.json)
verify the literal 15 kΩ resistors from each PNP emitter to
+12 V and each NPN emitter to −12 V for all four identical
pairs. Two independently imposed emitter potentials from
−9 to +9 V give 25 combinations and 150 native ngspice
terminal voltage/current observations, all matching independent
signed KCL (maximum error 2.17e−19 in the selected units).
Doubling the positive emitter resistor changes the port current
by 0.4 mA. These are passive port constraints, not actual emitter
voltages, transistor bias, beta, or folding qualification.
