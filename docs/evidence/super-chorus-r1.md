# Super Synthesis CHORUS Rev1: original source intake

The [original production project](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/CHORUS)
is pinned to commit 95bfdeef4712208439dd99124231f5c0bdf0751f.
The author's root and production README state CC0 for the original
project; separate third-party dependencies retain their own rights.
Twenty-nine selected original assets have both SHA-256 and exact Git
blob SHA-1 recorded. The native Rev1 schematic is a DipTrace DTSCH
binary and Rev1 board a DTBOARD binary, not a parsed logical graph.
There is no author PDF in this selected project revision.

The JLC BOM identifies STM32G431KBU3 and the Cube project identifies
STM32G431KBUx. The archived CHORUS_2024.elf is an ARM EABI5 hard-float
executable, entry 0x08002a95; it has not been executed or flashed.
The selected source files include original control, audio tick,
delay interpolation, filters, lookup tables and peripheral
configuration. That does not establish source-to-binary
reproducibility, complete firmware, or physical behavior.

Actual native schematic graph and conversion attempts return
HTTP 415, preserving the unsupported source boundary. Without a
verified native pin/net export and complete original topology,
no whole circuit DSP or physical qualification is claimed.

CP800: the original Rev1 BOM and placement each contain
66 distinct matching designators, 55 bottom and 11 top.
All placement centers lie within the original, independently
parsed closed Gerber outline (approximately 10–39 mm by
10–110 mm). The archive's ten exact members and drill tool
diameters are recorded. Renamed, duplicate and outside-board
placement controls are detected. The same Rev1 filename
is not proof of an actual manufactured batch, copper
connectivity or native schematic-to-board pin correspondence.
