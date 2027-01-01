# BMC116 VC Burst Generator

[Original author page](https://www.bartonmusicalcircuits.com/vcburst/index.html)
and [five-page documentation](https://www.bartonmusicalcircuits.com/vcburst/documentation.pdf)
describe a 12F683 with count, timed and random modes. The
stated 2.5–25 Hz, count 1–16, time 65 ms–1 s and 50% duty
are functional descriptions, not exact firmware evidence.
The provided page/PDF link no original program. Do not
invent the count mapping, timing or random sequence.
Page 3 prose claims roughly 11 V to 5 V at the gate input;
the drawn 220 kΩ/100 kΩ divider gives 3.4375 V before
diode drop under forced 11 V. Preserve the source
difference. Raster graph/convert both refuse HTTP 422.

[Source intake receipt](../../database/source-revision-audits/bmc116-intake-1080.json).

Full-page schematic review also refuses the dense raster and asks for a crop.

### CP1081 — source numbered role and population audit

The visible schematic assigns all eight 12F683 and fourteen
quad op-amp pin roles, seventeen discrete resistors, four
100 kΩ bussed pull-downs, four B100K tracks, five small
junction diodes plus LED, and seven capacitors.
Pin 4 is the gate-conditioned input, pin 5 output, pins
6/7 frequency/repeat CV and pins 2/3 random/mode.
The regulator symbol is labeled 7805L (VO/GND/VI at
1/2/3), while the BOM names 78L05. The 270 kΩ 15 V
alternative is a source suggestion, not an installed
value. No firmware configuration, ADC timing, native
board connectivity or fitted part is inferred.
[Receipt](../../database/source-revision-audits/bmc116-visible-roles-1081.json).
