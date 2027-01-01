# BMC070 Trigger to Gate Converter — source boundary

The original author page BMC 70 and five-page BMC070 PDF are pinned. The source describes gate extension or conversion between approximately 5 ms and 5 s, a direct T input and AC-coupled G input, CV and Length controls and nominal +5 V gate. The original prose states 0.012 V input threshold, while the drawing's 100 kΩ/1 kΩ divider fed by +12 V gives ideal 0.118811881 V (0.148514851 V at imposed +15 V). Both are retained without resolving the discrepancy by choosing one. The 100 kΩ/10 µF timing discharge path has ideal 1 s time constant, not a physical pulse-duration proof. The specified output-series resistor changes from 2.7 kΩ at ±12 V to 3.3 kΩ at ±15 V. The original TL074 8-pin DIP BOM notation conflicts with the 14-pin DIP socket.

The original raster document returns HTTP 422 for graph and conversion; page-3 visual review HTTP 200 needs review does not establish a native electrical graph. No actual threshold, gate timing or physical equivalence is claimed. See `database/source-revision-audits/bmc070-intake-1119.json`.

## Visible source roles and rail options

16 fixed resistors, six capacitors, two A100K pots, two switching diode and one LED directions, all 14 visible quad pins and ten numbered Eurorack header roles reconcile with the drawing and nominal BOM. G couples through 10 nF into the same trigger sense node that T connects to directly. The MOTM footprint shows four top-to-bottom functional positions (raw positive, ground, ground, raw negative) but no native pin numbering. The 3.3 kΩ output-series alternative at ±15 V is kept distinct from the nominal 2.7 kΩ population. Neither a fitted board nor the omitted ground plane is verified. See `database/source-revision-audits/bmc070-visible-roles-1120.json`.
