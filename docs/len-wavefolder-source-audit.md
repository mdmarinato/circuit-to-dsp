# Len Popp Simple Wavefolder V2 — pinned source review

Original author [Wavefolder V2](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Wavefolder)
identifies CC BY 4.0 and two channels with channel 1 normalled to channel 2.
Do not conflate this with V1's construction or the linked CGS52/Metalizer designs.
No native CAD/artwork redistributed.

## Checkpoint 346

Pinned exact root schematic, board, project and author README; all four
downloaded Git blob SHA-1 identities match the exact previously registered
repository tree and SHA-256 recorded. Native KiCad export produced one sheet,
97 placed symbols with no unresolved reference property, 60 components,
43 nets and 172/172 declared electrical unit contacts represented. A101 is
explicitly pinless/excluded from board. Strict flat XML inventory agrees.
Original same-revision PCB comparator refuses four anonymous plated pads
(two each RV1/RV2); do not infer numbering or waive the refusal. Author's
reported two-channel and normalled relationship is not yet an independently
audited topology or DSP claim. No complete source, simulation or hardware
qualification.

[Actual source intake receipt](../database/source-revision-audits/len-wavefolder-intake-346.json).

## Checkpoint 347

Actual KiCad 10.0.8 original same-revision DRC with project configuration,
unchanged source snapshot: exit 5, 90 general warnings, 5 unconnected errors
(GND, IN-ATTEN-1/2, OUT-1/2 reported as same-net labels), 59 schematic parity
field warnings. Seven original ignored checks recorded without changing
settings. Anonymous plated-pad comparator refusal remains independent.
No copper or physical certificate.

## Checkpoint 348

Reviewed full 60-component/172-contact literal ledger, all 30 signal
resistors and four coupling capacitors, two 100 kΩ pot tracks, four pairs
of complementary 2N3906TAR and 2N3904 PBFREE sharing base and collector
but separate emitter paths, exact TL074BCN/TL072BCP numbered pins,
power and 9-pin mating interface. J3.TN is OUT-1; J1 normal ground.
All six targeted mutated contacts (normal, pot wiper, shared collector,
op-amp feedback, output coupling and mating connector) refused. This
does not imply ideal diode substitution or actual transistor/op-amp
behavior; original PCB and DRC refusals remain.

## Checkpoint 349

Isolated exact original 499 kΩ input series resistor and 100 kΩ gain-pot
resistance divider. Actual ngspice 54 fixed cases (two channels, three
resistance fractions, three explicit external source impedances, three
explicit wiper-load conditions including unloaded) at three frequencies,
two observed nodes, 324 complex comparisons. All pass independent
analytic divider equation; max 1.95e-16 V, measured wiper gain 0.014950–0.150251
V/unit across these bench conditions. Changed 499 kΩ→49.9 kΩ and changed
wiper fraction controls refused, errors 0.478 and 0.0698 V. The chosen
loads are explicit diagnostics, not actual TL074 input load or pot taper.
No nonlinear folding, full circuit, PCB or hardware qualification.

## Checkpoint 350

The literal source manufacturer is ON Semiconductor/Fairchild 2N3906TAR for
four PNPs and Central Semiconductor 2N3904 PBFREE for four NPNs. The source NPN
datasheet URL points to onsemi, inconsistent with the specified manufacturer;
do not substitute onsemi's NPN model. Official [Fairchild/onsemi datasheet](https://www.onsemi.com/download/data-sheet/pdf/2n3906-d.pdf)
identifies exact TAR ordering and the depicted E/B/C lead order; official
[Central 2N3903/2N3904 datasheet](https://my.centralsemi.com/datasheets/2N3903.PDF)
page 2 identifies 1 emitter, 2 base, 3 collector and PBFREE suffix in ordering
notes. Both pin diagrams visually reviewed. All eight original TO-92 footprints
have numbered local pads 1 rectangular, 2/3 circular at 0/2.54/5.08 mm and the
same flat-side silk line, 24 selected pad-net identities match literal XML.
Not assembly, copper continuity or full board comparison.

Actual manufacturer [Central SPICE search](https://my.centralsemi.com/content/engineering/spicemodels/index.php)
for 2N3904 returned only CP392V-2N3904 bare die / CP392.LIB, not the specified
packaged part; no substitution. [onsemi model index](https://www.onsemi.com/design/technical-documentation?rpn=2N3906T&type=models)
did not yield an exact downloadable model in this attempt. Absence of a
model is not proven. No invented BJT model, no original vendor PDF/model
redistributed; original anonymous-pad/DRC and whole circuit refusals remain.

## Checkpoint 351

Exact isolated non-inverting input amplifier U1B/U1C: 100 kΩ negative
divider and 18 kΩ feedback, original 499 kΩ/100 kΩ gain input divider.
Original official TL074 macro execution refused, exact previously reviewed
linear-POLY algebraic translation used separately. Fixed ideal rail and
explicit output bench loads, **not** actual BJT base loading. 48 cases ×
7 frequencies ×2 observation nodes = 672 actual AC observations. Ideal
control independently matches 1.18 closed-loop gain within 1.60e-8 V.
All 336 wiper observations meet 0.001 dB/0.05-degree gate; base-drive
observation only 144/336, with 192 failures retained, max error 0.000374805 dB
and 0.797439 degrees over the unchanged ideal criterion. No folded output,
actual transistor model, whole circuit or physical qualification.

## Checkpoint 352

Exact isolated output amplifier U2B/U2A with original 10 kΩ input,
200 kΩ feedback, 1 kΩ series resistor, 10 µF coupling capacitor and
100 kΩ pull-down, explicit external collector-drive and jack-load bench
conditions (not actual BJT load/source). Original TL072 macro execution
refused; separate exact reviewed linear-POLY algebraic translation.
32 fixed cases, seven frequencies, two nodes, 448 actual normalized
small-signal AC observations. Independent ideal inverting/coupling equation
matches ideal control within 4.20e-7 V. Each finite node only 64/224 passes
unchanged ideal criterion; 320 refusals retained, worst 0.246404 dB and
13.9221 degrees. No actual BJT collector source, capacitor ESR, folded-output,
original model, whole circuit or hardware claim.
