# Super Synthesis SCANNER revision 2: exact source intake

[Author's pinned module](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/SCANNER),
by Chris McDowell. The root and production module README at
the same revision explicitly declare CC0 and identify SCANNER
as the CV part of a four-way crossfader, not an audio VCA.

## Checkpoint 592

[Diagnostic](../../scripts/check_super_scanner_intake.py) and
[receipt](../../database/source-revision-audits/super-scanner-intake-592.json)
bind nine original assets by both SHA-256 and Git blob SHA-1:
root and production README, two-page author schematic PDF,
DipTrace schematic, main PCB and panel, assembly BOM, placement
CSV and main-board Gerber archive. Native authoritative
pin/net export remains unavailable. Actual local Circuit2DSP
HTTP intake and conversion refuse the .dch with 415; exact
two-page vector PDF has 1094/629 vector objects, both review
endpoints return needs_review, graph and convert refuse 422.
Both pages were visually inspected, not automatically
transcribed as complete connectivity. No model, DSP playback,
physical layout continuity or installed part is qualified.

## Checkpoint 593: original manufacturing identity and geometric bounds

[Diagnostic](../../scripts/check_super_scanner_manufacturing.py) and
[receipt](../../database/source-revision-audits/super-scanner-manufacturing-593.json)
verify all 98 original BOM and placement designators match, no
duplicates or missing references; 26 root references and 18 per
channel across four channels. There are 86 bottom and 12 top
placements, all inside the original Gerber rectangular outline
(approximately x=10–39 mm, y=10–114 mm). The 14-entry main
Gerber archive CRCs pass, with seven through-drill tool
diameters; both rename and true duplicate controls refuse.
This compares manufacturing records and centroid bounds only,
not pin nets, pad correspondence, routed continuity or fabrication.

## Checkpoint 594: manual two-page contact and hierarchy review

[Diagnostic](../../scripts/check_super_scanner_visual_ledger.py) and
[receipt](../../database/source-revision-audits/super-scanner-visual-ledger-594.json)
record the visible author PDF pin labels with local review node
names, not native DipTrace net names. All 26 root components
and 18 repeated channel components match the expanded 98 BOM
identities/values. The review has 261 visible numbered contacts
including explicit jack normals; the five even physical J2
connector pins are not shown and are not invented. Four visual
channel instances share IN; each lower NEXT drives the next
higher LAST, bottom LAST is GND, highest NEXT is unconnected.
Position-to-manufacturing-suffix mapping is not established.

Important: R1 is a 100 kΩ crossfade between the two TL072
summing inputs (not a simple ground attenuator), and channel
R24 goes to J4 normal pin 1, **not** tip pin 2. D6 and the LED
driver positive input connect to the tip. The physical switch
state and native graph remain unqualified. Wrong BOM resistor
control is refused; no automatic native contact claim.

## Checkpoint 595: conditional root CV control response

[Diagnostic](../../scripts/check_super_scanner_cv_dc.py) and
[receipt](../../database/source-revision-audits/super-scanner-cv-dc-595.json)
exercise the visually reviewed R1 crossfade into the two TL072
virtual-ground summing inputs, R5 offset pot, 86.6 kΩ input
resistors and three 100 kΩ feedback/interstage resistors. The
two CV voltages, 5 V reference, ±12 V supplies and electrical
pot fractions are imposed. The translated TI TL072 family
macromodel is not an exact TL072CD grade or installed-device
qualification. Sixty of 81 native DC cases satisfy the
0.01 V comparison and ±8 V ideal linear interval; all 21
refusals are ideal overdrive. Maximum in-range error 0.292 mV.
Incorrectly grounding the R1 endpoint changes the comparison
by 3.464 V. Pot shaft law, physical reference supply and
actual four-channel loading remain unqualified.

## Checkpoint 596: conditional offset ladder and NEXT followers

[Diagnostic](../../scripts/check_super_scanner_offsets.py) and
[receipt](../../database/source-revision-audits/super-scanner-offsets-596.json)
retain the five 100 kΩ resistors and four TL074 voltage
followers. Ideal taps are 4/3/2/1 V at forced 5 V. The
reference is imposed at 4.9/5.0/5.1 V, the neighboring LAST
summing potential is imposed at −2/0/+2 V through its
original 20 kΩ resistor (the highest NEXT has no neighbor),
and D7 injection is explicitly imposed at 0/50 µA. All
18 cases/144 observations agree within 0.130 mV using
the translated TL074 family macromodel. Doubling the upper
ladder resistor changes the comparison by 0.6668 V.
No actual LM4040 5 V reference supply, D7 conduction,
exact TL074PW grade, or full cascade is qualified.

## Checkpoint 597: conditional single scan-channel A/C stages

[Diagnostic](../../scripts/check_super_scanner_channel.py) and
[receipt](../../database/source-revision-audits/super-scanner-channel-597.json)
retain the original R16/R17/R22 100 kΩ, R18/R21 20 kΩ,
R19/R23 100 kΩ networks. IN, NEXT and LAST are forced.
D7 is explicitly open or clamped at an arbitrary **diagnostic**
0.65 V forward-drop condition, not an inferred device law.
The independent ideal relations are A = 2×plusA − IN
and C = 5×(A − LAST), with explicit raw C load. Actual
translated TL074 family DC agrees in 24/48 cases (12
open and 12 clamped); 24 are retained ±8 V ideal
overdrive refusals, worst in-range error 1.456 mV.
Doubling R19 changes the comparison by 3.3315 V.
D6 output rectifier, LED feedback, physical J4 normal
contact and actual 1N4148WS model are not qualified;
this is not a full scanner or playable DSP.

## Checkpoint 599: exact archived part manufacturer documentation

[Diagnostic](../../scripts/check_super_scanner_parts.py) and
[receipt](../../database/source-revision-audits/super-scanner-parts-599.json)
bind original author-archived part PDFs by SHA-256 and Git blob
identity and all 12 corresponding BOM references. TT Electronics
P0915N-EC15BR100K is the B linear taper, nominal 100 kΩ,
standard ±20%, 20 Ω maximum residual and 300±10° mechanical
travel; it is not an actual measured knob response. The VCC
VAOL-3LAE2 document specifies typical 1.8 V, maximum 2.0 V
at 20 mA only, not a drop prediction at the circuit's LED current.

Crucially, the original archived WQP518MA drawing shows the
switch contact pair numbered 2/3, while the original SCANNER
PDF symbol labels the switch pair 1/2 and ground 3. Same-number
physical mapping is therefore not assumed. Actual DipTrace
library/footprint remapping and installed jack continuity are
unresolved; no schematic repair or physical switch statement.
The different audio-taper orderable control is refused.
Third-party documents are not redistributed.

## Checkpoint 600: archived pot tolerance boundary

[Diagnostic](../../scripts/check_super_scanner_pot_bounds.py) and
[receipt](../../database/source-revision-audits/super-scanner-pot-bounds-600.json)
retain the original R1/R5 topology and the author-archived
P0915N document's nominal 100 kΩ, ±20% total tolerance and
20 Ω residual upper bound. Three totals (80/100/120 kΩ),
ideal electrical endpoints, explicit 20 Ω endpoint segments
and electrical midpoint are diagnostic conditions rather
than actual shaft positions. For forced CV1=3 V, CV3=−1 V
and reference=5 V, all 33 translated TL072 family DC cases
agree within 0.248 mV. The R5 midpoint total tolerance
changes the independent root output by 0.20113 V.
The actual installed pot and residual/contact behavior remain
unmeasured; no hardware or whole-circuit DSP claim.

## Checkpoint 601: conditional output jack return and D6 boundary

[Diagnostic](../../scripts/check_super_scanner_jack_boundary.py)
and [receipt](../../database/source-revision-audits/super-scanner-jack-601.json)
retain the source's 220 Ω series resistor and R24 100 kΩ on
the **normal** contact, not directly on the tip. The raw
amplifier output is imposed; D6 is explicitly open or
clamped at a diagnostic 0.65 V drop without a device model.
The two switch states are hypothetical, not a physical
same-number claim. Of 40 cases, 35 anchored native passive
DC cases match independent KCL; five cases with disconnected
normal and no external return are refused before simulation.
An always-connected R24 mutation differs by 9.507 mV.
The actual diode leakage, LED driver input bias, native
footprint and inserted/empty physical contact state could
alter the real result and are not qualified.
