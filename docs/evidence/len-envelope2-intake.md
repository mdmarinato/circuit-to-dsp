# Len Popp Dual Envelope Generator (Envelope2): original source intake

The [author's notes](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Envelope2/README.md)
document two ADSR generators, linear/log curve selection, optional bus gate and
channel-1 to channel-2 gate normalization. These are documented features,
not independently measured envelope times or DSP behavior. The source
requires the ATmega328P firmware and +5 V in addition to ±12 V power.

At exact revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`, the original
root, both reachable sheets Main and PanelPower, PCB, project, README, BOM,
author schematic PDF, firmware sketch, runtime headers and lookup-table
generator sources/project files were retrieved and checked against the exact
Git blob identities and SHA-256. The original sketch carries a permissive
software license notice separate from the author CAD license. No original CAD,
firmware or model is copied into this repository. The sketch directly
includes two exact local headers and the external Arduino SPI library;
the original Arduino/AVR execution environment has not been emulated.

Three native sheets are reachable; 69 components, 53 nets, 228 declared
electrical contacts are represented by the literal XML inventory.
The strict schematic and board comparison both refuse the original
declared-unit/pinless-component presentation. The original board census
reports four unnumbered NPTH mechanical pads and sixteen anonymous plated
potentiometer pads. None is silently treated as an electrical connection.

Original KiCad DRC exit 5: 84 general violations (79 warnings, five errors),
19 unconnected errors, and 88 schematic parity warnings. Six checks ignored
by the project remain ignored; no additional waiver or repair was applied.

Evidence: [CP450](../../database/source-revision-audits/len-envelope2-intake-450.json)
and [CP451](../../database/source-revision-audits/len-envelope2-drc-451.json).
State remains **observed_blocked**: source and firmware reviewed, not a
compiled or timed AVR device, complete DSP or physical circuit. Next:
original firmware/runtime dependencies and exact pin/clock/lookup-table
semantics, independent actual numerical and I/O-boundary checks.
