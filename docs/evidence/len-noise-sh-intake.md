# Len Popp legacy Noise / Sample & Hold original-source intake

The [pinned source project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Noise-SH)
declares **CC BY-SA 4.0** in its module README. This item-specific
license is distinct from other Len Popp modules. No original source
CAD, library or artwork is redistributed. The author explicitly
describes the PCB file as a placement guide for external Delptronics
Module Construction Set boards, not the complete fabricated board;
the actual external board layout remains unavailable.

Thirteen original assets are verified against exact Git blob SHA-1
and SHA-256. The legacy root declares PanelMisc and Main children.
The [literal intake script](../../scripts/check_len_noise_sh_intake.py)
counts 123 original component unit declarations, including 45 power
symbol blocks and 71 distinct non-power references (78 non-power
units). The original custom library contains 29 definitions and
none of its referenced symbol names are absent. Six symbol instances
refer to external, not author-pinned, power library definitions
(+12VA ×4, −12VA ×2). These declarations are not resolved net
connectivity.

KiCad 10.0.8 actual exact-source export exits 0 and declares all three
sheets, but emits zero components, nets and contacts. A separate
byte-identical local library alias under the conventional cache
filename yields the same empty result. Both observations are
refused; a zero exit code is not valid circuit extraction.
[Exact intake receipt](../../database/source-revision-audits/len-noise-sh-intake-533.json).
No synthetic netlist, white/pink noise, S&H, internal timer, board
or physical equivalence is certified.

## Exact legacy symbol pin geometry (checkpoint 534)

The [literal pin geometry diagnostic](../../scripts/check_len_noise_sh_literal_pins.py)
uses the source's own unchanged local symbol library, and the official
[KiCad symbols 5.1.10 power library](https://gitlab.com/kicad/libraries/kicad-symbols/-/raw/5.1.10/power.lib)
(tag points to 6dec5004b6a2679c19d4857bda2f90c5ab3a5726) with exact
SHA-256 45f1d0bb79a64566db52e189f9109c430fb364b4b4882397bcc9f9ebadf5516f.
This restores the documentary definitions of +12VA and −12VA as a
version-matched reconstruction, not proof of the author's actual
installed symbols. The script applies each literal legacy component
unit, convert selector and orthogonal orientation matrix to the
declared symbol pin coordinates; 281 pin declarations result (236
non-power and 45 power). Eight coordinate groups have coincident pins;
U3 pins 7 and 14 appear in two units each and are kept separately.
The sole pinless declaration is the original Delptronics MCS board H1.
[Receipt](../../database/source-revision-audits/len-noise-sh-literal-pins-534.json).
No wire graph or external PCB connectivity is assumed from geometric
coincidence. No author library replacement or source mutation.

## Literal legacy wire partitions (checkpoint 535)

[Diagnostic](../../scripts/check_len_noise_sh_wire_graph.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-wire-graph-535.json)
retain the unchanged source and version-matched symbol boundary.
Across the two leaf sheets, 326 axis-aligned segments, 73 explicit
junctions, 28 global labels, one local label and 17 explicit no-connects
are read literally. Fifty-five unsplit crossings are not joined.
Only endpoints, explicit junctions, unambiguous pin/label anchors
and identical global names (including named power symbols, excluding
flags) contribute connectivity; local names are sheet scoped.
All 281 declarations occur in 78 partitions: 61 connected or named,
17 explicitly no-connected, zero unmarked single-pin or wire-only
partitions. Both repeated U3 power-pin identities resolve to the
same graph partitions independently, without forcing a connection.
The original two differently named but wired-together pairs are
GND/LED-TRIG-C and +12V/RV-CLOCK-FREQ-1. They are recorded, not renamed
or inferred by matching similar text. Crossing, T-junction, collinear
overlap, unsupported bus/hierarchical marker and ambiguous-anchor
controls exercise the graph rules. This is a literal reconstruction
diagnostic, not a successful original CAD export, external construction
set board model, verified physical circuit, or playable DSP.

## Independent placement-guide and BOM partition discrepancy (checkpoint 536)

The unchanged original PCB placement-guide pad assignments provide an
independent comparison of the reconstructed literal geometry. The
[diagnostic](../../scripts/check_len_noise_sh_board_partition.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-board-partition-536.json)
read 79 net codes (including zero), 70 footprint references, four
anonymous plated pads and all 234 unique numbered contacts. Both
the schematic and board have 78 contact partitions, but only 75 are
bijective. Three panel jack tips are cyclically different:

| Header | Literal schematic | Placement-guide pad assignment |
| --- | --- | --- |
| J9.10 | J8.T | J6.T |
| J9.15 | J6.T | J7.T |
| J9.20 | J7.T | J8.T |

All three literal schematic routes are independently witnessed using
three exact consecutive wire endpoint segments, not by labels or
an inferred crossing. This is an observed documentary disagreement,
not evidence of how the author's physical board was wired. The BOM
lists 68 of the 71 schematic references, with 68 matching literal
values; J9, J10 and J11 (construction-set connectors) are absent.
The placement guide omits the pinless H1 (the construction-set board).
No substitutions, inferred board wiring or jack reassignment are
made. An exact full-circuit assurance is refused.

## Conditional forced linear output transfer (checkpoint 538)

[Diagnostic](../../scripts/check_len_noise_sh_forced_signal.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-forced-signal-538.json).
Exact source U2A input resistor R10 15 kΩ, feedback R14 100 kΩ,
white branch R27 3.9 kΩ/C17 1 nF, and U2B R16/R17 10 kΩ with
C16 10 nF feedback are bound to seven literal pin partition witnesses.
A forced signal at R10's C14 boundary excludes the original transistor
noise source. Idealized operational amplifiers (explicit numerical
open-loop gain 10⁹) drive separately declared 10 kΩ, 100 kΩ and 1 MΩ
loads at the white and pink source ports, not the disputed panel.
Across nine load pairs and ten frequencies (20 Hz–60 kHz), all 270
complex observations agree with independent ideal closed forms within
10⁻⁶; maximum absolute error 6.45×10⁻⁸. Doubling C16 changes the
1 kHz pink-port transfer by 2.2085 and is detected. These are
conditional linear transfer observations, not a validated noise
generator, noise spectrum, real TL072 package, downstream jack
routing, complete DSP, or physical equivalence.

## Translated TI TL072 forced signal comparison (checkpoint 539)

[Diagnostic](../../scripts/check_len_noise_sh_tl072_signal.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-tl072-signal-539.json)
use the pinned publicly available TI TL072.301 single-channel
macro already identified by the Adder study. The original unmodified
macro invocation was refused by this runner; the existing documented
linear POLY translation, not a substitute fitted model, executes.
U2.4 and U2.8 are literally named −12VA and +12VA; the supplies are
explicitly forced to symmetrical ±11 or ±12 V for this diagnostic,
not obtained by solving the original supply network. Eighteen
load/rail combinations, ten frequencies and three outputs yield 540
observations, with fixed 0.1 dB/2° limits. 378 pass through 10 kHz;
all 162 at 20, 40 and 60 kHz exceed phase tolerance. Maximum gain
error is 0.05664 dB and maximum phase error 8.989°. No limits were
relaxed; the actual packaged TL072BCP, original noises, disputed
panel/external board, whole circuit and physical fidelity remain
unqualified.

## Conditional header pairing and source/guide role distinction (checkpoint 540)

[Diagnostic](../../scripts/check_len_noise_sh_header_boundary.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-header-boundary-540.json).
Both original custom J9/J10 symbols declare the same 24 numbered and
named contacts. As a **conditional** same-number pairing only, J5.T
would be IN-SAMPLE in both documents. J6.T would be INOUT-TRIG in the
schematic versus OUT-HOLD in the guide; J7.T OUT-NOISE versus
INOUT-TRIG; J8.T OUT-HOLD versus OUT-NOISE. The two pot contact
assignments agree between schematic and board metadata. RV7 pin 1
faces the explicit back-side no-connect, pin 2 +12V/RV-CLOCK-FREQ-1,
pin 3 RV-CLOCK-FREQ-2; RV8 pin 1 faces RV-SLEW-1, pins 2 and 3
RV-SLEW-2. The bridge is not added to the source graph.

The manufacturer's [MCS description](https://www.delptronics.com/module-construction-set.php),
checked 31 December 2026, describes separate boards and header mating;
its [planning templates](https://www.delptronics.com/documents/MCS-Circuit-Planning-Templates.pdf)
were inspected and cover 8 HP and 10 HP component boards. Its linked
[control connections guide](https://www.delptronics.com/documents/MCS-Control-Connections.pdf)
returned a verification page, not a readable PDF. No attempt was
made to bypass that response. This documentary observation provides
no author-matched 4 HP board revision, installed mating continuity,
or physical jack assignment. Both alternatives and the block remain.

## Conditional hold slew transfer (checkpoint 541)

[Diagnostic](../../scripts/check_len_noise_sh_slew.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-slew-541.json).
The exact literal U4 follower networks, C18 1 µF, R18 1 kΩ
and RV8 1 MΩ with original BOM LOG taper are audited. Under the
explicit conditional same-number mating hypothesis only, RV8 pin 1
meets the first follower output, and pins 2/3 meet C18 and the second
follower input. Drive the first follower with a forced held voltage,
excluding the unqualified JFET, leakage and trigger circuit. Four
fixed electrical resistance cases (0 as an ideal short, 10 kΩ,
100 kΩ and 1 MΩ) do not imply any angular setting or realistic
end resistance. Three explicit loads and eight frequencies yield
288/288 complex observations within 10⁻⁶ of the independent RC
closed form, maximum 2.0×10⁻⁹. Doubling C18 produces a 0.31623
complex error at the original nominal 1-second pole frequency
0.15915 Hz. This is a conditional slew transfer, not whole S&H
operation, real pot taper position, external mating or physical
fidelity.

## Actual translated TL074 conditional slew (checkpoint 542)

The [diagnostic](../../scripts/check_len_noise_sh_tl074_slew.py)
and [receipt](../../database/source-revision-audits/len-noise-sh-tl074-slew-542.json)
bind the exact U4 supply names (+12V/RV-CLOCK-FREQ-1 and −12V)
and execute the previously pinned TI TL074.301 single-channel
macro with the same documented linear POLY translation; the original
untranslated invocation was refused. The ±11/12 V rail values are
forced, not a solved supply. Twenty-four resistance/load/rail cases,
eight frequencies and three probes give 576 observations; 530
pass 0.1 dB/2°, with 46 refused (18 at 20 kHz, 28 at 60 kHz).
Thirty-six refusals are at the explicit ideal pot short, where
C18 is directly presented to the modeled first follower; all 1 Hz,
10 Hz, 100 Hz and 1 kHz observations pass. The largest complex gain
deviation reaches 35.095 dB at the ideal-short 60 kHz case, rather
than being silently attributed to measurement precision. This is
an observed translated model/ideal-short boundary, not proof of
an actual physical oscillation, actual endpoint resistance, installed
TL074BCN or entire S&H. No source alteration or tolerance change.

## Primary InterFET J309 device-reference evidence (checkpoint 543)

[Diagnostic](../../scripts/check_len_noise_sh_j309.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-j309-543.json)
bind the source BOM's actual InterFET J309 manufacturer and three
literal Q3 S/D/G source partitions. The official [InterFET CTC-023
reference-model document](https://interfet.com/wp-content/uploads/jfet-spice-modeling-ctc-023-interfet.pdf)
is verified by SHA-256 ab2ae384ea84b31e94311a109efd0b07e09279c2364e43fc059f53e4338508cb.
All three published J309-L/M/H models and the manufacturer's
suggested GMin=102 fS are parsed from the N0072SL table, not invented
or re-fitted. Only the documentary MFG token is not submitted in
the SPICE model syntax; numeric parameters remain exact. The
PDF and model table are not redistributed. Six forced VGS and
four VDS values at 27°C for each of three reference corners give
72/72 actual DC drain-current observations within 1 nA of the
independent piecewise channel equation, max 9.981×10⁻¹³ A.
Wrong VTO=0 changes one result by 19.644 mA. Gate currents are
recorded but not independently validated as physical leakage.
No manufacturer reference corner establishes the installed part,
actual gate pulse, sample/hold acquisition or physical fidelity.

## Conditional J309 acquisition of original C15 (checkpoint 544)

[Diagnostic](../../scripts/check_len_noise_sh_j309_acquire.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-j309-acquire-544.json)
retain the three exact primary InterFET reference models and original
C15 10 nF hold capacitor. A declared small ±100 mV forced source
ramp (1–2 µs) and ideal VGS=0 replace the actual upstream buffer,
trigger diode/bias network, and downstream TL074 load for this
limited acquisition study. Six native transient runs sample twelve
explicit times through 20 µs, 72 observations total. All are within
0.5 mV of independently integrated bidirectional channel equations
(excluding capacitance/leakage terms); max 17.491 µV. Doubling C15
changes the acquisition by 23.817 mV, detected independently.
No actual gate-driver pulse, large-signal source, hold leakage,
installed part, or subsequent circuit dynamics are qualified.

## Conditional off-state incremental gate feedthrough (checkpoint 545)

[Diagnostic](../../scripts/check_len_noise_sh_j309_hold.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-j309-hold-545.json).
The reproduced primary J309 reference models and C15 10 nF are
retained. An explicitly forced gate falls to VGS=−5 V over
10–11 µs, then the independent source moves ±100 mV over
50–51 µs. The native hold voltage after release at 49 µs anchors
a separate independent depletion-capacitance charge-conservation
comparison (not a prediction of the release or absolute leakage).
All 36 incremental observations pass 2 µV, maximum 3.06 nV;
zeroing the two gate capacitances misses a 44.53 µV increment.
The observed gate-release shift before the baseline spans approximately
−2.59 to −2.46 mV across three reference models, explicitly
recorded without independent qualification. The true diode/R15
driver, downstream TL074 loading, physical leakage/hold time,
and source panel remain unqualified; no source repairs.

## Base-install numerical replay (checkpoint 546)

The base requirements do not include SciPy. An import-blocked
focused test failed at CP545; the two new reference solvers now use
explicit bounded-step RK4 and bracketed bisection rather than that
unlisted dependency. The import-blocked focused tests pass.
[Replay diagnostic](../../scripts/check_len_noise_sh_j309_base_deps.py)
and [receipt](../../database/source-revision-audits/len-noise-sh-j309-base-deps-546.json)
re-execute the native experiments and retain all 108 exact native
trace hashes and actual observations from CP544/545; 108/108
continue to meet their original predeclared limits. The independent
acquisition reference differs at most 2.22×10⁻¹⁰ V and off-state
charge increment at most 1.98×10⁻¹⁶ V. No base dependency was added,
historical receipts were not overwritten, and no scope was promoted.

## Conditional ICM7556 timing network (checkpoint 547)

[Diagnostic](../../scripts/check_len_noise_sh_timer_rc.py) and
[receipt](../../database/source-revision-audits/len-noise-sh-timer-rc-547.json).
The source BOM specifies Renesas/Intersil ICM7556IPDZ. Primary
[FN2867 rev.10.01, 5 March 2020](https://www.renesas.com/en/document/dst/icm7555-icm7556-datasheet?r=528316)
was accessible as web-document text/figures: alternate astable
configuration (Eq. 2/3), separate monostable RC charging to 2/3 supply
(Fig. 6). Direct exact PDF download returned HTTP 403, so no PDF
hash or executable device model is asserted; no bypass was attempted.
The exact source U3 pin pairs, R26 4.7 kΩ/R20 1.5 kΩ/C8 4.7 µF,
R21 82 kΩ/C9 1 µF, and the conditional RV7 1 MΩ LIN header
mapping are bound. Both control-voltage pins are explicit no-connects.
The clock control is separately fixed to 0, 100 kΩ or 1 MΩ
electrical resistance, not a proven shaft setting. Ideal charge and
discharge states (1/3↔2/3 supply) and mono charge (0→2/3)
at forced 11/12 V yield 14/14 native RC crossing intervals compared
with independent log expressions; maximum relative error 2.40×10⁻⁸.
Nominal 12 V conditional A charge times span 20.20 ms to 3.278 s,
A discharge 4.887 ms, and B mono charge 90.086 ms. Doubling R20
changes the discharge time by 4.887 ms. This does not solve the
comparator, timer output dynamics, trigger transitions, actual
discharge transistor, physical device or original whole signal path.
