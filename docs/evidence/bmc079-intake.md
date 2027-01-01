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

CP750: actual forced-buffer PWL replay of the visible 100 Ω plus
A1M time rheostat/0.1 µF path. Four electrical time fractions,
8,192 samples at 192 kHz, separate exact first-order-hold oracle.
All four pass with worst 0.129 µV error. Three independently
specified electrical threshold-fraction pairs are compared
against the actual and reference passive states using an explicit
100 µV equality margin. Of 98,304 candidate mathematical
decisions, 98,299 agree exactly; five margin frames are refused,
not assigned a real comparator state. A 100 kΩ instead of 1 MΩ
time rheostat differs by 1.775 V. No fitted taper, diode-OR
waveform, actual gate voltage, or hardware timing is inferred.

CP751: the nominal ±12 V 2.7 kΩ / 2.2 kΩ divider and the separate
documented ±15 V 3.3 kΩ / 2.2 kΩ alternative are both measured
with five imposed post-diode voltages and four hypothetical receiver
loads. Actual ngspice matches independent loaded DC equations in
40/40 cases. At forced rail voltage after the diode, the unloaded
nominal comparisons give 5.3878 V and 6.0000 V respectively;
that is not a claim that the comparator delivers the rail after
a real diode or that the gate is exactly +5 V. Reusing the 12 V
divider in the 15 V variant changes the conditional output by
0.7347 V. Actual raw comparator saturation, diode and LED loading,
logic threshold and physical hardware remain unqualified.

CP752: separate translated TL074 candidate STAY comparator using
the visible +rail 100 kΩ/1 kΩ threshold and 100 kΩ diode-OR
pull-down. Post-diode comparator voltages are explicitly imposed,
the highest positive voltage controls the ideal OR node, and both
zero means no imposed driver. Nominal ±15 V macro and extrapolated
±12 V are separate. Under two hypothetical raw output loads,
164/168 non-equal conditions pass both node-voltage and sign
guards, and 28 exact equality frames are refused. All 168
candidate sign decisions agree; four both-low cases fail the
strict zero-node assumption (raw modeled bias through the 100 kΩ
pull-down gives −4.19 to −4.49 µV). The model still predicts STAY
high in those cases; they are not silently set to zero or removed.
Swapped comparator polarity is detected. No actual diode-OR,
dynamic switching, raw gate or hardware qualification follows.

CP753: translated TL074 RISE and FALL candidate with both original
threshold networks retained but the buffer and delayed signal
independently imposed. The four documented supply/resistor
combinations, three independent electrical gang pairs and three
buffer voltages give 252 non-equal DC cases and 72 exact-threshold
refusals. All 252 satisfy both polarity and node guards (largest
node deviation 4.772 µV); the reversed RISE input mutation changes
the candidate output sign. The ±15 V nominal macro and extrapolated
±12 V results remain separate. This does not establish a dynamic
comparator transition, actual diode loading, gate timing, fitted
gang tracking, or complete hardware equivalence.

CP755: source-pinned visual review of each nominal schematic
component and terminal. The original BOM text independently agrees
with 20 discrete resistors, five capacitors, five switching diodes,
three LEDs, one TL074 package and two pots (three electrical
sections). The visible schematic review retains every TL074 pin
1–14, each wiper-to-endpoint tie, both polarized bulk capacitor
orientations and all ten numbered X1 Eurorack contacts. There are
99 terminal incidences for that reviewed connector variant,
excluding the off-panel jacks. The four functional MOTM contacts
are recorded separately without invented numbering; jack tip
wirepads and the shared named GND are preserved without native
jack contact IDs. Counts and explicit endpoint contracts detect
omission, swapped comparator pins, wiper misrouting, X1 return
misrouting and reversed negative-rail electrolytic. These are
review keys, not original PCB reference designators or an
independently extracted native netlist. Native PCB routing, ground
fill and physical continuity remain unverified.

CP756: separately measured visible rail filters with 10 Ω series
and 10 µF + 10 nF ideal shunt capacitors on each rail, including
the non-driven rail. Three forced ripple patterns, three explicit
hypothetical loads, both rail variants and eight test frequencies
give 144/144 matched independent complex AC comparisons (maximum
3.47e-16 V/V). Removing the negative-rail bulk capacitor changes
the response by 0.696 V/V at 1.59 kHz; removing only the bypass
changes it by 0.000495 V/V. This measures neither actual TL074
current consumption nor real supply impedance, ESR, package
coupling or PCB ground continuity.
