# BMC094 Trimmed Balanced Outs: source boundary

The original [project page](https://www.bartonmusicalcircuits.com/trimbal/index.html)
and [build documentation](https://www.bartonmusicalcircuits.com/trimbal/documentation.pdf)
were retrieved from the registered Barton source. Their exact source hashes
are recorded in the CP709 receipt. The visible page 2 channel uses a 68 kΩ
input series resistor and 50 kΩ trim rheostat with the wiper bonded to its
ground end, a TL084 voltage follower (pins 2/3/1) and equal-10 kΩ inverter
(pins 13/12/14). Both output legs have a 100 Ω series resistor and parallel
10 µF nonpolarized and 10 nF coupling capacitors. The optional 10 kΩ trim
from the BOM is a separate documented configuration, not the nominal
50 kΩ. Four TL084 DIP packages are listed; eight channels are described
but only one is drawn. The power filter and bypass are described rather
than drawn in the channel schematic.

Two distinct PCB variants are described, 100 × 70 mm wirepad and
100 × 77 mm DB25. The DB25 is named as Tascam pinout but the native
numbered mapping is not provided in the source channel diagram. The
calibration text names BMC84 while the cover says BMC094. The ground-fill
remark is not continuity evidence. Neither fitted revision, all sixteen
amplifier units and associated numbered nets, actual board continuity,
nor calibrated output has been verified. Actual converter graph and
convert return 422; schematic review returns needs_review. No author
drawing or vendor data is redistributed.

Replay: `python scripts/check_bmc094_intake.py --directory /path/to/exact/source`.

CP710: the visible wiper-to-ground-end connection implements a rheostat,
not a conventional three-terminal divider after the 68 kΩ series
resistor. Actual ngspice nominal 50 kΩ and separately documented optional
10 kΩ configurations, six electrical fractions, three hypothetical source
resistances and three signed input voltages pass all 108 before-coupling
DC comparisons against independently calculated load currents/voltages.
Ideal finite amplifier gain is explicitly hypothetical. Worst voltage
error 6.36 µV, wrong conventional divider changes the half-trim node
by 0.279 V. This is internal DC only; the real outputs are capacitor
coupled, so it is not a claim of DC output, fitted trim tolerance, actual
TL084 behavior or calibration.

CP711: actual independently forced ideal positive/negative driver pairs
into each original 100 Ω resistor and parallel 10 µF/10 nF coupling
network (combined nominal 10.01 µF). Across three drive orientations,
four differential loads, three explicitly grounded side-load pairs and
eight frequencies, all 288 complex two-leg measurements agree with
independent two-node admittance equations; worst error 1.07e-14 V/V.
A series-capacitor substitution differs by 0.733 V/V.
The original BMC094 differs from BMC047's series capacitor arrangement
and internal ground reference. No shunt is silently added to the source:
all side loads are hypothetical receiver loads. Pure differential-only
DC return, actual capacitor ESR/leakage, connector mapping, phantom
tolerance and full installed channel remain unqualified.
