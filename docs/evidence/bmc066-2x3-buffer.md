# BMC066 4HP 2×3 Buffer

- [Original author project](https://www.bartonmusicalcircuits.com/4hp/2x3buffer/index.html).
- [Original PDF](https://www.bartonmusicalcircuits.com/4hp/2x3buffer/documentation.pdf), page 2 drawing, page 3 BOM, page 4 board images.
- [Receipt](../../database/source-revision-audits/bmc066-intake-879.json) and [replay](../../scripts/check_bmc066_intake.py).

The original dual TL072 buffer has two independent inputs and three
series-resistor outputs per channel. The raw IN1 tip goes to the
IN2 switching contact; with IN2 unpatched both input 100 kΩ
shunt resistors load the same signal, not the first buffer's
output. Each output has its own 1 kΩ resistor. The schematic
and prose identify 0.01 µF supply bypass capacitors; the BOM
lists 0.1 µF. The BOM also lists one TL072 and two DIP
sockets; the actual population is unknown. The author warns
that the PCB trace image omits ground connections. Original
graph and conversion refuse the image PDF (HTTP 422), so
actual jack pins and native PCB continuity are unqualified.
No original schematic art is redistributed and no physical
or complete DSP equivalence is declared.

## Visible terminal roles and candidate jack drawing (CP880)

[Receipt](../../database/source-revision-audits/bmc066-visible-connectivity-880.json)
and [replay](../../scripts/check_bmc066_visible_connectivity.py) retain
70 logical visible incidences, including seven explicitly unwired
jack-normal contacts. IN2 uniquely has its normal wired to the
raw IN1 tip, not the buffered output. The author's PDF links
the PJ-323M orderable, and the previously pinned
[vendor drawing](https://www.taydaelectronics.com/datasheets/files/A-2557.pdf)
identifies candidate numbered contacts 3 sleeve, 4 tip and
5 normally closed. The original symbols do not expose their
physical contact numbers; the drawing cannot establish installed
PCB remap or omitted ground traces. The bypass and socket
population discrepancies remain unresolved.
