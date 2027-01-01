# BMC079 Rise and Fall Detector: original source boundary

The original [project page](https://www.bartonmusicalcircuits.com/risefall/index.html)
and [build documentation](https://www.bartonmusicalcircuits.com/risefall/documentation.pdf)
were obtained from the registered Barton source; exact asset hashes
are recorded in CP748.

The visible page 2 schematic shows 100 kΩ input shunt and TL074
buffer (inverting/noninverting/output 2/3/1), a pair of threshold
branches each through 220 Ω and one A100K dual-gang rheostat
section to separate 1 MΩ resistors and opposite rails, and a
time path through 100 Ω plus A1M rheostat and 0.1 µF shunt.
Wipers are visibly bonded to one rheostat end. RISE and FALL
compare the intermediate rail-offset thresholds and the delayed
voltage; STAY receives the diode-OR comparator outputs, pulled
to ground by 100 kΩ and compared against 100 kΩ/1 kΩ reference
from +12 V. All three gate outputs are diode-fed 2.7 kΩ/2.2 kΩ
dividers with independent LED paths. The ±15 V build instructions
explicitly change gate series resistors to 3.3 kΩ and allow separate
1.2 MΩ or 1.5 MΩ threshold rail resistors. Keep these separate
documented alternatives, not substitutions into the ±12 V build.

The author's raster source graph/convert are rejected; page 2
review returns needs_review. No native board pin/net mapping,
actual dual-gang taper/matching, diode/comparator output voltage,
timing or physical equivalence is inferred. No demo audio or
original drawing redistributed.

Replay: `python scripts/check_bmc079_intake.py --directory /path/to/exact/source`.
