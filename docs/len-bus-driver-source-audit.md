# Len Popp Bus Driver source audit

## Checkpoint 244

Pinned original [Len Popp Bus Driver](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Bus-Driver), exact source, PCB, project and author README byte identities. Author labels the design CC BY 4.0. Source material is not redistributed. Native root is one reachable file and one sheet; KiCad exports without diagnostic. Inventory: 24 components, 22 nets, 84/84 declared numbered contacts, explicitly excluded pinless A1. Original PCB has 84 numbered pad identities across 23 electrical refs, two padless footprints G2/G4 and no anonymous pads. Contact partitions match, but literal labels differ on seven contacts across five partitions. Do not equate renamed identical partitions with literal label equality or copper continuity.

Original same-revision DRC exit 5: 67 general warnings, nine unconnected errors, 32 schematic parity warnings (two extra footprints, 23 field mismatches, seven net conflicts). No source modification, waived refusal, or full-source/physical claim. Retain the panel and bus outputs as independent, and the explicit switch isolation and two grounded input normal contacts; next step is complete literal contact ledger and independently bounded simulation.

- [Native source and PCB declared-partition receipt](../database/source-revision-audits/len-bus-driver-intake-244.json)
- [Original DRC receipt](../database/source-revision-audits/len-bus-driver-drc-244.json)
