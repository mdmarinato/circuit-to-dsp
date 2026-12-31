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
