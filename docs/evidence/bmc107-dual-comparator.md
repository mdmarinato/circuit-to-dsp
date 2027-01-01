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

### CP991 — loaded threshold and grounded-normal consequence

Both original 100 kΩ tracks have finite Thevenin resistances
`100k*f*(1-f)`. The two wiper feeds form a loaded passive mix,
rather than an unloaded arithmetic average. All 180 combinations
of original ±12 V and the three author ±15 V feed alternatives,
five threshold positions, three CV positions and three applied
voltages agree with independent SPICE (worst 2.67e-15 V).
At the original positive threshold endpoint with grounded CV,
the modeled threshold moves from 6 V at either CV endpoint to
6.6667 V at its midpoint. This is a conditional contradiction of
CV-knob independence in the source description; test the physical
ground normal, track and amplifier before any claim of exact
threshold behavior. No alternate circuit was presumed.
[Receipt](../../database/source-revision-audits/bmc107-loaded-threshold-991.json).

### CP992 — conditional raw diode logic

Both rail alternatives, four binary words, three unequal imposed
raw-level pairs (0.6–0.95 of rail) and three fixed diode drops produce
72 isolated SPICE cases, all matching the six independent node
equations and the one-hot relative truth table. The BOTH and NONE
clamps operate on the raw outputs; each ONLY positive node rises
through its 100 kΩ/100 kΩ divider and the other comparator
controls the negative node, whose unclamped level is rail/11,
not an assumed 1.2 V. Worst comparison error was 1.78e-15 V.
These are imposed states, not actual 1N4148 I–V, equal-current sharing,
amplifier output headroom, hysteresis or timing.
[Receipt](../../database/source-revision-audits/bmc107-forced-logic-992.json).

### CP993 — six identical output divider roles, supply-specific changes

The 12 V source uses 2.7 kΩ series and 2.2 kΩ shunt; p6 changes
only the series resistors to 3.3 kΩ for 15 V. Across imposed raw
swings, diode drops, output loads and both binary states, 144/144
SPICE comparisons match the independent divider formula. Conditional
high output spans 2.5628–6 V, not a universal exact 5 V; the source
provides no numerical tolerance for its nominal gate level.
This is not a measured output voltage or simultaneous actual device
current limit. [Receipt](../../database/source-revision-audits/bmc107-gate-dividers-993.json).

### CP994 — weak raw-level logic refusals with a generic static junction

An explicit generic silicon Shockley model (not a fitted 1N4148)
and independent monotone nodal roots agree numerically in 32/32
cases including weak forced raw levels and equal high/low magnitudes.
Only 20/32 cases meet the intended logic word. Twelve weak-level
logic refusals remain; the correct voltage solution is not evidence
that the intended digital state is obtained. Worst complex-free
DC voltage error 0.184 µV against the preset 20 µV limit.
Actual diode dynamic behavior and device swing are not established.
[Receipt](../../database/source-revision-audits/bmc107-shockley-logic-994.json).

### CP995 — weak swing boundary holdouts

For the generic static junction from CP994, equal-magnitude imposed
raw signs yield zero-margin boundaries of approximately 0.4632 V
(equal signs) and 2.6010 V (opposite signs) at 12 V; 0.4690 V
and 3.1522 V at 15 V. These are conditional model roots only.
Independent SPICE at 99% and 101% of each root matches the
reference in all 16 cases and classifies all eight below-root
holdouts as logic refusals. The 12 CP994 refusals remain.
No threshold or tolerance of the actual module was inferred.
[Receipt](../../database/source-revision-audits/bmc107-logic-boundary-995.json).

### CP996 — distinguish two pin-compatible dual candidates

Original TI [TL06xx table 5-1](https://www.ti.com/lit/ds/symlink/tl062.pdf)
and [TL022 SLOS076 page 1](https://www.ti.com/lit/ds/symlink/tl022.pdf)
are pinned by exact hashes, not redistributed. The eight-pin TL062
and TL022 candidates both match the eight dual signal/supply roles;
the TL064 column matches the 14 quad roles (30 comparisons total).
The TL022 drawing labels pin 4 GND, used as negative supply
in split-rail operation. The separate ten-pin TL022U is not used.
Matching pins cannot resolve the actual BOM/schematic discrepancy
or establish interchangeable input, slew or overload behavior.
[Receipt](../../database/source-revision-audits/bmc107-candidate-pin-roles-996.json).

### CP997 — compiled admitted raw-state decisions

The sixteen strong raw-level cases from CP994 (both rails,
four signs and the two normalized magnitude pairs 0.6/0.65
and 0.9/0.9) qualify only this isolated ideal truth-table
exercise. Actual Vult-generated JS and native C++ match all
49,152 scalar decisions per host exactly across six binary
outputs. Reset/partition replay is exact; the native host
refuses four invalid controls including a tie, weak levels,
out-of-range and unqualified magnitude pairs. All earlier
weak-swing refusals stay in the evidence. This is not a
model of comparator switching, analog gate voltage or the
actual module. [Receipt](../../database/source-revision-audits/bmc107-logic-vult-997.json).

### CP999 — asymmetric held-input overlap refusal

The conditional static generic diode model agrees with SPICE in all
16 unequal/swapped, equal and strong-word control cases across both
rails. However, only 12/16 intended logic words pass: with raw
(+9,+2) V at 12 V rails, BOTH input margin is +2.47519 V and 1ONLY
input margin is +2.73108 V simultaneously. Swapping the raw voltages
swaps the ONLY request; the 15 V case has the same overlap. All four
functional refusals are kept distinct from numeric agreement and the
earlier 12 weak-level/eight below-boundary refusals. These are
comparator-input voltage requests, not jack output voltages, physical
gate overlap, duration, actual overload recovery, or a fitted device.
[Receipt](../../database/source-revision-audits/bmc107-asymmetric-logic-999.json).

### CP1000 — voltage brackets for asymmetric input-request overlap

With one imposed raw source fixed at +9 V, the generic static
junction equations put the BOTH input zero crossing at −0.481165 V
and the corresponding ONLY crossing at +4.781625 V for ±12 V.
For ±15 V the crossings are −0.486937 V and +4.779307 V.
The swapped channels give the same boundaries. Sixteen independent
SPICE brackets at ±10 mV around those roots pass all numeric and
sign-side comparisons; eight inside brackets show overlapping
requests. The span is an input-voltage range, not a time duration
or an assertion about actual comparator recovery or gate jacks.
CP999's four functional refusals remain.
[Receipt](../../database/source-revision-audits/bmc107-overlap-brackets-1000.json).

### CP1001 — original board artwork corroboration

The pinned author p5 rendering without traces visibly labels the
dual as TL062P and quad as TL064P, corroborating p3 rather than
resolving the TL022 BOM. All 11 visible wirepad names correspond
to the schematic; the 10 signal wirepads map by author instructions
to jack tips, 0V to the CV2 sleeve and the CV1/CV2 switches to
ground. The assembled dual marking is not reliably readable.
The artwork is not a native PCB netlist or measured copper
continuity, and numbered physical jack pins remain unknown.
[Receipt](../../database/source-revision-audits/bmc107-board-artwork-1001.json).
