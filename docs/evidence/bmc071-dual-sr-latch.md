# BMC071 4HP Dual SR Latch — source boundary

The original BMC71 author page and four-page BMC071 PDF are pinned. The source describes two CD4001 NOR-based set/reset latches, each with two comparator-conditioned inputs and nominal +5 V output. The schematic and prose specify 0.01 µF ceramic input and bypass capacitors; the BOM lists seven 0.1 µF capacitors. The input RC time constants consequently differ by a factor ten (1 ms versus 10 ms), retained separately. Short pulses reduce but do not eliminate overlapping Set and Reset, and neither actual power-up state nor release ordering of the forbidden simultaneous-input condition is inferred.

Raster graph/convert requests return HTTP 422; page-2 visual review HTTP 200 needs review does not establish native topology. No actual capacitor population, physical NOR timing or complete DSP equivalence is claimed. See `database/source-revision-audits/bmc071-intake-1129.json`.
