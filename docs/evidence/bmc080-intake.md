# BMC080 diode ladder low-pass filter: original source intake

The [author's registered project page](https://www.bartonmusicalcircuits.com/diodelpf/index.html)
links the six-page
[construction document](https://www.bartonmusicalcircuits.com/diodelpf/documentation.pdf).
The exact file identities are recorded in CP758; source bytes and
demonstration audio are not included in this repository.

Page 3 shows two seven-diode columns with four 0.1 µF cross-coupling
capacitors, a 2N3904 differential input pair and an additional
2N3904/2N3906 current-control pair. The differential output is a
TL071P section with two 10 µF coupling capacitors and nominal
10 kΩ / 470 kΩ resistor pairs. The output 1 kΩ series path and
6.8 kΩ + A50K resonance rheostat with 10 µF coupling are separate.
The cutoff summing resistors and both CV inputs are retained.

The author specifies ±12 V and expressly leaves ±15 V untested.
Do not silently qualify a ±15 V variant. The original page-3
schematic labels the two rail bypass capacitors **0.1 µF**. The
page-4 explanation and page-5 BOM instead specify **0.01 µF**
each. Both remain source evidence; the actual fitted values
are unknown. The four ladder capacitors are 0.1 µF in both;
the discrepancy involves only the two rail bypass components.
The switching diode BOM permits alternatives, and native
transistor/package/jack numbering is not available in this PDF.

Actual original PDF import: graph and convert both return HTTP
422, and page 3 schematic review returns HTTP 200 with
`needs_review`. This is a registered reviewed source case, not
a complete native graph, playable hardware clone, or physical
measurement. Next: measure the conditional bias, output and
current-control boundaries before attempting a bounded nonlinear
ladder model; retain all component and source ambiguities.
