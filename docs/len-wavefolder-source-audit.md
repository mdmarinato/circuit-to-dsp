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
