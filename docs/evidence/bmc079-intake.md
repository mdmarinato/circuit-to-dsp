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

CP749: original visible threshold branches forced to ideal buffer
voltages −5, 0 and +5 V, seven electrical fraction pairs (including
explicit hypothetical gang mismatch), and all four separately
documented rail/resistor configurations: ±12 V with 1 MΩ or the
±15 V variant with 1, 1.2 or 1.5 MΩ. Actual ngspice yields
84/84 conditional DC tap comparisons; the lower threshold always
lies below and the upper threshold above the forced buffer in
this tested domain. Worst numerical error 1.78e-15 V. Wrongly
feeding both thresholds from positive rails changes the lower
threshold by 1.148 V. These are not fitted dual-gang taper/matching,
finite buffer loading, actual comparator state/timing, or
hardware qualification.
