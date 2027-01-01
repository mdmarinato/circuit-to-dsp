# BMC097 Rectifier and Recombiner: original source boundary

The original [author page](https://www.bartonmusicalcircuits.com/4hprec/index.html)
and [February 14, 2023 build documentation](https://www.bartonmusicalcircuits.com/4hprec/documentation.pdf)
were retrieved from the registered Barton source, verified by exact SHA-256.
No author demo audio was retrieved.

The visible page 3 template comprises an inverting input sum (two DC
inputs and one 0.1 µF capacitor-coupled AC input, each 100 kΩ), two
inverting precision half-wave converters, a pair of independently
normalized return jack inputs into two more inverting converters,
and an inverting recombination sum. The feedback resistors sense the
rectified nodes before the 1 kΩ output series resistors; the incorrect
polarity diode bypasses the feedback path. Six amplifier sections
(TL074P four, TL072P two), eight diodes and all fifteen 100 kΩ nominal
resistors and three 1 kΩ output resistors are consistent with the visible
template and parts list. Device grade, all numbered jack/PCB contacts
and fitted assembly remain unverified.

The drawing labels the upper first-stage converter NEGOUT and the lower
POSOUT. The prose instead describes the upper as producing positive
voltage and the lower as negative. Preserve both observations; do not
resolve actual installed polarity by guessing from prose. The visible
jack normal edges are NEGOUT-to-NEGRET and POSOUT-to-POSRET. Their
numbered physical footprint mapping, installed switching, full power
continuity and finite amplifier/diode behavior remain unverified. Actual
converter graph and conversion return 422; schematic review needs_review.
No complete circuit or physical 1:1 claim is made.

Replay: `python scripts/check_bmc097_intake.py --directory /path/to/exact/source`.

CP724: the original three-input summing stage is evaluated separately
from the two nonlinear rectifiers. Equal 100 kΩ branches and feedback,
explicit 0.1 µF only on the AC input, five independent/mixed signed
drive conditions including cancellation, three hypothetical source-resistance
tuples, eight frequencies and an explicitly hypothetical ideal finite
amplifier. Actual ngspice matches the independent complex KCL oracle
for 120/120 cases, worst 4.000 µV/V. Omitting the AC capacitor changes
the 5 Hz response by 0.954 V/V. Actual TL074 loading, diode behavior,
native contact/routing and full module remain unqualified.
