# Len Popp Dual Mixer source audit

## Checkpoint 256

Original [Len Popp Dual Mixer](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Mixer2), author CC BY 4.0, two literal reachable sheet files, same-revision PCB/project/README. Actual KiCad export without diagnostic; unique literal contact inventory 82 components, 44 nets, 226/226 declared unique contacts. Both strict schematic and board classifiers refuse missing or duplicate declared unit pins. Eleven explicit pinless components: excluded cable, six screw/standoff hardware items and four custom non-connected mounting holes. Review each by exact library, declaration, and board/BOM exclusion rather than allowing arbitrary pinless symbols.

Original board has 20 anonymous pads: 16 unassigned plated pot pads and four nonplated mounting holes. Original DRC exit 5: 89 general warnings, 18 unconnected errors, 114 parity warnings (4 extra footprints, 67 fields, 43 net conflicts). No original source modified, no source or physical certification.

- [Literal source intake and strict refusal](../database/source-revision-audits/len-mixer2-intake-256.json)
- [Original DRC receipt](../database/source-revision-audits/len-mixer2-drc-256.json)

## Checkpoint 257

The original strict schematic refusal is retained in its receipt. Separate narrow parser recognition of three exact reviewed mechanical symbols requires unique pinless library declaration, correct H reference/value/footprint, exact board/BOM exclusion and an empty single unit. It does not assign a net to any of them. Replayed exact original source now yields strict declared contact coverage: 82 components, 44 nets, 20 cross-sheet nets, all 226 declared contacts represented, 11 explicit pinless refs. Same PCB still refuses anonymous electrical pad. Six copied actual XML mutations (removed exclusion, wrong mounting footprint, added library pin, contact on pinless, unknown identity, duplicate library) refused. No arbitrary missing-pin exemption, PCB or source certification.

[Same-original narrow mechanical replay](../database/source-revision-audits/len-mixer2-mechanical-257.json).

## Checkpoint 258

Complete literal 82-component/226-contact ledger: eight 100 kΩ level pots (resistance positions only), six grounded input jack normals, J4 output normal through R15 to second summing node and J8 explicitly unconnected normal, 18 mating pin identities. Four literal 5.6 pF feedback compensation capacitors, two 51 Ω output resistors, exact 1N4148 detector branches with 100 nF / 100 kΩ, two original WP59SURKCGKW indicators, TL074BCN and TL072BCP parts, 75 kΩ / 11 kΩ / 36 kΩ / 200 Ω reference divider. Preserve every path; no guessed detector conduction, LED threshold, pot taper or actual rail. Five copied XML controls (pot wiper, output normal, compensation, LED polarity, mating) refused. Original PCB and physical claims remain blocked.

[Literal full contact ledger and mutations](../database/source-revision-audits/len-mixer2-topology-258.json).

## Checkpoint 259

Actual ideal AC reduced signal bench, explicit open detector branch only (not an asserted state of the original diodes). Literal four 5.6 pF feedback caps, actual loaded 100 kΩ pots in two fixed resistance profiles, 1 kΩ source, 100 kΩ external fixture load, selected 16 of 64 input masks, both J4 positions, six basis drivers. 384/384 cases pass independent analytic transfer over 16,128 complex probes; max 2.79e-8 V. Omitted first feedback-cap control fails by 0.0551 V. No actual diode conduction, finite amplifier, remaining masks, LED thresholds or hardware validation.

[Ideal reduced signal receipt](../database/source-revision-audits/len-mixer2-ideal-259.json).
