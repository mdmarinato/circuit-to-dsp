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
