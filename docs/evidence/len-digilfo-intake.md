# Len Popp voltage-controlled digital LFO source

## Exact original legacy inventory and firmware (checkpoint 563)

The [original DigiLFO project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/LFO-DigiVC)
is registered at the existing pinned catalog revision. The
module design's README declares CC BY 4.0. The original sketch,
TimedTask header and numerical-table generator implementation
have separate MIT-style permission notices; the provided table
and generator header are exact source artifacts, not authored
replacements. Seventeen original assets (schematics, PCB guide,
libraries, project/BOM, PDFs and five firmware/generator files)
have both SHA-256 and exact Git blob SHA-1. No original source
or firmware is redistributed by this receipt.

The author identifies KiCad 5.1.10-1, Arduino IDE 1.8.18,
optional Visual Studio 2019 table generation, and an ATmega328P
controller with three waveform outputs. The author PCB is a
placement guide on external Delptronics MCS boards, not a
complete fabricated PCB. Author rate, waveform and CV tracking
statements are source descriptions only.

[Diagnostic](../../scripts/check_len_digilfo_intake.py) and
[receipt](../../database/source-revision-audits/len-digilfo-intake-563.json)
recover two literal reachable legacy sheets and 110 component
unit blocks: 47 power symbols and 63 non-power unit blocks,
58 distinct non-power literal reference strings. Two separate
100 nF capacitor blocks both bear **C?**, with original stamps
610DAFA9 and 610DB012. They remain unannotated, not assigned
new reference numbers. The local library has 31 definitions;
the two external DAC symbol instances MCP4821/MCP4822 are not
bound to the actual author's installed library.

Both original KiCad 10.0.8 export and byte-identical local
cache-alias diagnostic return exit 0 and two sheets, but zero
components, nets or contacts. Both are refused. Original
firmware is identified, not compiled or executed yet. No
source connectivity, arbitrary substitution, complete DSP
or physical equivalence is certified.
