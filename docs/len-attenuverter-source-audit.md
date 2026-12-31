# Len Popp Dual Attenuverter: original native source intake

[Pinned original project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Attenuverter), Len Popp CC BY 4.0 per original README. Two gain and offset channels with source-normalled inputs and output mixing. Review lane; no original CAD or artwork redistributed.

## Checkpoint 227

Exact two-sheet native KiCad hierarchy exported without diagnostic; 47 components, 32 nets, 160/160 declared unit contacts represented; A1 explicitly pinless. Original PCB comparison refuses 10 anonymous unassigned plated pads on RV1-RV4 and U3/U4. Do not infer their electrical/mechanical meaning or modify original. Logical source coverage only; no full source certification, playable model, or physical equivalence.

[Observed receipt](../database/source-revision-audits/len-attenuverter-intake-227.json).

## Checkpoint 228

Exact four-file original DRC exit 5: 93 general issues (92 warnings and one starved thermal error), 18 unconnected errors, 74 schematic parity warnings (4 extra footprint, 42 field, 28 net). Original anonymous plated pad refusal remains unwaived. No copper continuity, fabrication or physical qualification.

[Observed DRC receipt](../database/source-revision-audits/len-new-source-drc-228.json).
