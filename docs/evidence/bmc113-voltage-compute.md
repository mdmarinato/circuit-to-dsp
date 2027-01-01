# BMC113 Voltage Compute

Original [author page](https://www.bartonmusicalcircuits.com/4hp/voltcompute/index.html)
and [four-page documentation](https://www.bartonmusicalcircuits.com/4hp/voltcompute/documentation.pdf)
are pinned in the [intake receipt](../../database/source-revision-audits/bmc113-intake-1019.json).
The six outputs are LOW, HIGH, +SUM, -SUM, A-B and ABS_DIF.
The p2 drawing uses a 200 kΩ direct feed, 100 kΩ half-wave
feed and 100 kΩ feedback at the absolute-value recombiner.
The prose describes unity absolute difference; literal gain
must be tested independently, not silently normalized.
The raster source is refused for graph and conversion (HTTP 422);
fitted devices, jack numbers, physical headroom and timing
are not verified. Source artwork and audio are not redistributed.

### CP1020 — literal six-output and spare roles

The original p2 drawing contains 150 logical terminal incidences:
24 resistors, eight capacitors, six diode symbols, ten amplifier
sections including the grounded spare follower, eight three-contact
jack symbols, six supply pin roles and 14 drawn power connector
positions. BOM resistor and capacitor quantities agree. The input
jack symbols show grounded normal and sleeve roles; output normal
contacts are open in the drawing. HIGH and LOW diode polarities
are opposite. The package-role groups derive from visible
section numbers, not actual PCB assignment; numbered physical
jack pins remain unknown.
[Receipt](../../database/source-revision-audits/bmc113-visible-connectivity-1020.json).
