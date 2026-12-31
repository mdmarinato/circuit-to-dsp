# Original Len Popp SSI2140 four-pole VCF source intake

The [pinned original project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/VCF-4P)
declares CC BY 4.0 in the module README. This is a distinct four-pole
SSI2140 low-pass circuit, not the CEM3320 state-variable filter or
a generic ladder replacement. The author states that R31 scaling
may need adjustment for chip variation, gives RV9/RV10 trim or fixed
4.7 kΩ alternatives, and documents filter capacitor material choices.
These are source-stated options, not installed or measured facts.
The separate drilled mechanical panel design is not an electrical
sheet reachable from this project's root.

Seven original assets (root, PanelPower sheet, PCB/project, BOM,
README, schematic PDF) are pinned by Git blob SHA-1 and SHA-256.
The [intake](../../scripts/check_len_vcf4p_intake.py) exports fresh
KiCad XML in an isolated work directory. Two reachable sheets,
74 components, 48 nets, 198/198 declared electrical contacts are
represented; strict native schematic/PCB matching still refuses
missing or duplicate declared unit pins. Four anonymous NPTH and
eight anonymous plated pads remain unbound. [Intake receipt](../../database/source-revision-audits/len-vcf4p-intake-519.json).

No original assets redistributed, no guessed SSI2140 behavior,
no full source, copper, self-oscillation, trim, playback or physical
fidelity certification. Next: exact original DRC and pad partitions,
primary pin and calibration documentation, bounded output/control
diagnostics and measured hardware.

## Exact original DRC (checkpoint 520)

The [same-revision original DRC](../../scripts/check_len_vcf4p_drc.py)
produces exit 5: 72 general warnings (68 footprint-library and 4
silk-edge), 8 unconnected errors and 133 schematic-parity warnings
(2 duplicate footprints, 4 extra footprints, 57 symbol-field
mismatches, 70 net conflicts). The six original ignored checks
remain unchanged. [Receipt](../../database/source-revision-audits/len-vcf4p-drc-520.json).
No copper certification, source edits or inferred waiver.

## Exact electrical contact ledger (checkpoint 521)

The [literal topology check](../../scripts/check_len_vcf4p_topology.py)
enumerates all 198 electrical contacts, including every SSI2140
pin. The source's four cells follow C→B→A→D, each with original
10 kΩ feed/feedback, 200 Ω return and 1 nF timing capacitor.
The shared first-cell input pins 9/19 and exponential-control
pins 7/8, separately driven resonance branch, TL074 input
buffer and control summers, TL072 output/resonance amplifiers,
R31 nominal 33 kΩ and original trim contacts are bound without
inferential rewiring. Both mating connector contact maps have
eight identical pins. Seven deliberately altered contact controls
refuse. [Exact ledger](../../database/source-revision-audits/len-vcf4p-topology-521.json).
No chip model, transfer function or physical PCB closure is inferred.
