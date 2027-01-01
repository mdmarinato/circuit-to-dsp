# BMC075 Envelope Follower: original source boundary

The original [project page](https://www.bartonmusicalcircuits.com/envelope/index.html)
links the case-sensitive [build documentation](https://www.bartonmusicalcircuits.com/envelope/Documentation.pdf).
The lowercase URL returns 404; the author-linked PDF and page hashes
are pinned in CP735. The visible p3 input stage has 0.1 µF coupling,
A100K input level, 470 kΩ feedback and **100 pF** feedback capacitor.
The p5 BOM also says 100 pF, but p3 explanatory prose says 470 pF.
Both values remain documentary evidence; actual fitted value is unknown.

The source describes a peak track/hold envelope with transfer/reset
controlled by comparator thresholds and a separate dual-switch
discharge path to prevent hanging. Visible CD4066N power is 0 V VSS
and +12 V VDD (not the bipolar TL074 power rails).
The diagram labels transfer pins 8/9 control 6, reset pins 1/2 control
13, and discharge series paths 4/3 control 5 and 11/10 control 12.
The two hold capacitors and reset pulse capacitor are 0.1 µF; the
pulse shunt is 10 kΩ; smooth is A500K; gate trim B100K with diode
and 2.7 kΩ/2.2 kΩ divider. The p6 wiring text calls GO the tip of
the “ground jack”, while p2 describes a gate output and p3 visibly
shows GO after the gate divider. Preserve this conflict rather than
treating the output as ground. Actual native numbered routing,
populated components, switch state bounds, timing, gate output or
physical measurements remain unknown. Actual graph/convert paths
reject this raster schematic; the full-page review also returns 422 with 'Crop the scan to fewer labels.' No partial crop is treated as the complete original.

Replay: `python scripts/check_bmc075_intake.py --directory /path/to/exact/source`.
