# BMC114 Diode Break Shaper

[Original author page](https://www.bartonmusicalcircuits.com/dbreak/index.html) and
[five-page documentation](https://www.bartonmusicalcircuits.com/dbreak/documentation.pdf)
identify five diode-clipped bands and a shared break control. Page 3 has the
schematic, page 4 the BOM, and page 5 board illustrations and wiring pads.
The 200 kΩ break feed is drawn for ±12 V; the BOM specifies 270 kΩ for a ±15 V build.
The original allows alternate op amps and clipping diodes, so installed
characteristics cannot be inferred. The PDF graph and conversion routes refuse
the unqualified raster (HTTP 422). No native netlist, full PCB continuity,
diode behavior or physical equivalence is certified. No source artwork or audio
is redistributed.

[Source intake receipt](../../database/source-revision-audits/bmc114-intake-1045.json).

### CP1046 — visible component multiplicity and band routes

Page 3 visibly accounts for all 28 BOM resistors in the original 12 V
variant, eight potentiometers, twelve capacitors, ten clip diodes and ten
op-amp sections. The five bands connect consecutive signed ladder
boundaries. The five 100 kΩ level tracks share pin-1 (inverting input)
and pin-3 (noninverting input) buses; each wiper has a 10 kΩ feed.
Repeated op-amp pin triples are retained as visual roles rather than
guessed package assignments. Multiplicity and role agreement do not
certify the native pin netlist or PCB continuity.
[Receipt](../../database/source-revision-audits/bmc114-visible-roles-1046.json).
