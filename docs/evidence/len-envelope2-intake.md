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

## Actual original firmware slices, independent integer and SPI checks

CP453 compiled the exact original desktop lookup generator with explicit
standard-library include prelude on Linux, regenerating all 3,330 table
entries; header bytes match after CRLF normalization only. CP454 completed
the literal 69-component/228-contact ledger and 19 mating pin pairs; six
copied topology mutations were refused. Source Timer1 CTC OCR1A=799,
/1 prescale and 16 MHz resonator imply a conditional 20 kHz compare rate;
actual AVR timing was not measured. Six BOM value/part-code conflicts
(C11/C12, R8/R9, R16/R17) remain unresolved, not guessed.

CP455 compiled exact original extracted ADSR core with bounded host I/O,
explicit word width and little-endian check. CP456 compared nine original
and fresh host scenarios with an independent fixed-width integer reference:
all 73,286 frames and 146,572 channel values matched; the wrong logarithmic
divisor control was detected. CP457 compiled the exact DAC send function
and timer/gate interrupt logic on explicitly instrumented host SPI/port
stubs. All 146,572 words matched the independent pre-increment channel
values, B then A, CS low/LDAC high for both transfers and CS high/LDAC low
on completion; swapped-channel control was detected. This is logical
host instrumentation only. AVR binary, compiler integer promotions,
actual interrupt scheduling, SPI clock/electrical timing, analog output
stage and complete physical/DSP behavior remain unqualified.

[CP453 lookup tables](../../database/source-revision-audits/len-envelope2-tables-453.json),
[CP454 topology](../../database/source-revision-audits/len-envelope2-topology-454.json),
[CP455 host core](../../database/source-revision-audits/len-envelope2-host-core-455.json),
[CP456 independent reference](../../database/source-revision-audits/len-envelope2-core-reference-456.json),
[CP457 SPI](../../database/source-revision-audits/len-envelope2-spi-457.json).
