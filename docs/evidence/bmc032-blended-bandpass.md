# BMC032 Blended Bandpass

- [Original author project](https://www.bartonmusicalcircuits.com/bandpass/index.html).
- [Original dated PDF](https://www.bartonmusicalcircuits.com/bandpass/documentation.pdf), May 11, 2015, page 3 drawing and page 4 BOM.
- [Intake receipt](../../database/source-revision-audits/bmc032-intake-859.json) and [replay](../../scripts/check_bmc032_intake.py).

The original BMC32-labelled bandpass has two 0.02 µF integrators,
a dual-gang B100K frequency control with 470 Ω series resistors,
a B100K resonance control, A100K blend, and an SPDT inversion
switch. The blend output feedback resistor is 220 kΩ with 100 kΩ
input resistors, while the author describes an approximate gain
of two. The literal virtual-ground feedback ratio is 2.2;
loaded blend behavior requires a separate calculation. The
original drawing includes the supply filtering but does not
establish all actual fitted connector and PCB contacts. Graph
and conversion endpoints refuse the original image PDF (HTTP
422). No complete source graph, compiled DSP or physical
equivalence is certified; only original links, hashes and
factual review are stored.
