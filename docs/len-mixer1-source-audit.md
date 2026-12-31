# Len Popp Mixer1: original native source intake

[Pinned original project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Mixer1), Len Popp CC BY 4.0 per original README. Three-to-one mixer with adjustable input/output levels and indicator. This is an explicitly blocked review lane, no original CAD or artwork redistributed.

## Checkpoint 226

Original KiCad10 export exit 0 but emitted annotation error warning. Seven unresolved #PWR? reference properties in original native source. Review XML 41 components, 28 nets, 129/129 declared unit contacts, A1 explicitly excluded; eight anonymous unassigned plated pads on RV1-RV4 cause original PCB comparator refusal. No annotation or pad repair, no graph certification, no playable model or physical claim.

[Observed receipt](../database/source-revision-audits/len-mixer1-intake-226.json).

## Checkpoint 228

Exact three-file original DRC exit 5: 66 general warnings, 9 unconnected errors, 66 schematic parity warnings (4 extra footprint, 38 field, 24 net). Original annotation and anonymous plated pad refusal remain unwaived. No copper continuity, fabrication or physical qualification.

[Observed DRC receipt](../database/source-revision-audits/len-new-source-drc-228.json).
