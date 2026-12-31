# Len Popp Audiout source audit

## Checkpoint 281

Intake of the original [Len Popp Audiout stereo output module](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Audiout) from the already registered source, exact pinned commit and all five original files. Author item-level CC BY 4.0 confirmed in pinned README. The module specifies two inputs with left-to-right mono normal, independent headphone/line level controls, stereo headphone output and balanced stereo line outputs, and requires +5 V in addition to ±12 V. These are source descriptions, not validated electrical behavior.

Original native hierarchy dependency closure: two files and two declared instances. Actual KiCad netlist exported without diagnostic or modification. Literal and strict contact coverage independently agree: 58 components, 47 nets, 199/199 declared unit contacts, 20 cross-instance nets, zero pinless or absent contacts. The same-revision PCB comparator **refuses** four anonymous unassigned plated pads (two each RV1/RV2); identity/function not guessed. The original circuit is not source-certified, playable, DSP-qualified or physically verified. This adds a new *registered observed-blocked source case*, not a fictitious playable/stereo or AUX profile. Next actual original project DRC, literal power/output/normal ledger, and isolated signal and load validation with original component models.

[Exact pinned source intake receipt](../database/source-revision-audits/len-audiout-intake-281.json).

## Checkpoint 282

Actual original four-file project KiCad 10.0.8 DRC (temporary exact snapshot; original source unchanged), exit 5. 82 general warnings (62 library-footprint, 11 silk-edge, seven silk-overlap, two dangling tracks), 18 unconnected errors, 105 schematic parity warnings (four extra footprints, 58 symbol/field mismatches, 43 net conflicts). The unconnected labels include both balanced line output pairs and both headphone output nets. These are reported same-net label findings, not a claim about a fabricated PCB. Retain all diagnostics including the separate four anonymous plated-pad comparator refusal. No copper, source, whole circuit or physical qualification.

[Actual original Audiout DRC receipt](../database/source-revision-audits/len-audiout-drc-282.json).
