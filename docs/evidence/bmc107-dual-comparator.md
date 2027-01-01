# BMC107 Dual Comparator With Logic Outputs

Original [author page](https://www.bartonmusicalcircuits.com/dualcomp/index.html)
and [six-page documentation](https://www.bartonmusicalcircuits.com/dualcomp/documentation.pdf),
dated 2023-11-04; hashes and importer observations are pinned in the
[intake receipt](../../database/source-revision-audits/bmc107-intake-989.json).
The p3 drawing shows TL062P for the two main comparators while the
p4 BOM names TL022 and permits pin-compatible alternatives; neither
is silently selected as the fitted component. The four logic outputs
are BOTH, 1ONLY, 2ONLY and NONE. The p5 instructions ground the
CV jack normals; numbered physical contacts remain unknown.
The original ±12 V build and the p6 ±15 V series-resistor
change (plus optional threshold feed changes) remain separate.
Graph/review/conversion refuse the uncropped image PDF (HTTP 422).
No complete graph, physical gate timing, actual output level or
whole-circuit DSP has been certified. Source artwork and audio
are not redistributed.

### CP990 — visible connectivity

The exact p3 drawing accounts for 175 logical terminal incidences:
34 resistors, six capacitors, 14 signal diodes, four LED symbols,
four potentiometer tracks, six amplifier sections, four visible supply
pins, 11 wirepads and 14 connector positions. The population agrees
with the original resistor/diode/capacitor BOM. Logic is fed from
the raw comparator amplifier nodes before their individual output
diodes/dividers, not from O1/O2 pad voltage. BOTH diodes have their
anodes at the common positive input; NONE diodes have their
cathodes at the common negative input. Each ONLY negative branch
takes the other comparator's raw output. Physical jack pin numbers
and actual fitted dual amplifier remain unknown.
[Receipt](../../database/source-revision-audits/bmc107-visible-connectivity-990.json).
