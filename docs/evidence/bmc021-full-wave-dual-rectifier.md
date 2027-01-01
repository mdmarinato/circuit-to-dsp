# BMC021 Full Wave Dual Rectifier

- [Original author page](https://www.bartonmusicalcircuits.com/fwd/index.html).
- [Original dated PDF](https://www.bartonmusicalcircuits.com/fwd/documentation.pdf), November 5, 2016, page 4 schematic, page 5 BOM, page 6 PCB erratum.
- [Pinned intake receipt](../../database/source-revision-audits/bmc021-intake-839.json) and [replay](../../scripts/check_bmc021_intake.py).

The author describes two identical rectifier channels, with signal
AC coupling, manual/external bias, four TL074 amplifier sections per
channel, 1N4148 rectification and an optional 1N4733 limiter branch.
The first channel drawing includes numbered amplifier pins and
separate power drawing, but no complete numbered native graph or
board continuity proof. Author suggests optional channel 1 output to
channel 2 switching-jack normalization.

The final document page warns that the pictured PCB has reversed
positive/negative MOTM connector silkscreen labels. The actual board
revision, pad-to-rail continuity and assembly are not established by
this intake. Both the graph and conversion endpoints refuse the
image PDF (HTTP 422); schematic review is separate. No physical
fidelity, complete topology, or DSP export is qualified. Only source
links, hashes and factual scoped inventory are stored, not the author
PDF or artwork.

## Visible terminal roles (CP840)

[Receipt](../../database/source-revision-audits/bmc021-visible-connectivity-840.json)
and [replay](../../scripts/check_bmc021_visible_connectivity.py) preserve
the first visible channel's numbered signal sections, diode directions,
bias potentiometer roles and component values. The author's statement
that the channel is repeated reconciles the BOM population with the
separately drawn supply circuit. The resulting logical inventory has
136 terminal incidences excluding the optional connector, 146 with
the ten-contact Eurorack drawing, or 140 with the four-contact MOTM
drawing. The BOM specifies one selected power connector, not both.
Review-key labels are not inferred native designators. The alternate
board's documented silkscreen warning stays explicit; this review
does not determine the installed revision or actual pad continuity.

## Conditional input AC summing stage (CP841)

[Receipt](../../database/source-revision-audits/bmc021-input-ac-841.json)
and [replay](../../scripts/check_bmc021_input_ac.py) compare the original
visible input shunt, 0.1 µF AC coupling, 100 kΩ input/feedback,
external linear bias pot and its 200 kΩ summing branch using finite
hypothetical amplifier gain and an independent Thevenin solution.
The manual bias pot is held at an AC-grounded endpoint, and the
following nonlinear rectifier is not loaded into this isolated test.
Three source-resistance pairs, five external electrical fractions,
three stimulus combinations and eight frequencies yield 360/360
comparisons within 10 µV/V (maximum 3.0 µV/V). Omitting the coupling
capacitor yields 0.788 V/V error in the mutation test. These are
ideal conditional response comparisons, not physical TL074 or pot
mechanical taper measurements.

## Conditional DC bias loads (CP842)

[Receipt](../../database/source-revision-audits/bmc021-bias-dc-842.json)
and [replay](../../scripts/check_bmc021_bias_dc.py) include the drawn
two 100 kΩ linear pots with both 200 kΩ summing resistors, forced ±12 V
rails, the original DC-blocking input capacitor and finite
hypothetical amplifier gain. Five manual and five external electrical
fractions, three external biases and two source impedances yield
150/150 operating points matching an independent loaded Thevenin
solution at the 100 nV limit (maximum 1.78 femtovolts in this solver
comparison). Replacing the 200 kΩ manual-bias sum resistor with
100 kΩ produces 2.31 V error. This does not establish fitted pot
travel, actual TL074 behavior, bias-rail loading or physical
calibration.

## Forced precision rectifier and recombiner (CP843)

[Receipt](../../database/source-revision-audits/bmc021-forced-rectifier-843.json)
and [replay](../../scripts/check_bmc021_forced_rectifier.py) isolate the
visible precision rectifier and 200 kΩ/100 kΩ recombiner, using forced
conducting branches with hypothetical 0.4/0.6/0.8 V drops, not actual
1N4148 models. The ideal recombiner target is negative absolute value.
The finite-gain ngspice implementation passed 15/18 tested
comparisons under the original 30 µV limit; three exceed the limit
(up to 43.2 µV), and three exact-zero branch selections remain
explicitly refused. Reconnecting feedback to the pre-diode node
produces a 1.20 V mutation error. No limits have been widened; real
diode current/voltage and switching are unqualified.

## Independent finite-gain diagnosis (CP844)

[Receipt](../../database/source-revision-audits/bmc021-finite-rectifier-844.json)
and [replay](../../scripts/check_bmc021_finite_rectifier.py) derive
separate 60-digit KCL equations for the two imposed diode branches and
recombiner. The 18 frozen CP843 cases and 18 new holdout cases match
the finite-gain solution (36/36 at the separate 100 pV guard; maximum
5.33 femtovolts). The three earlier ideal-target refusals are retained,
and three further holdouts exceed the original 30 µV ideal guard.
All forced forward branch currents have the expected sign, but the
imposed drops are not device I/V models. Exact zero branch selection
remains unqualified. No physical or full-circuit claim changes.

## Author-optional limiter omitted output AC (CP845)

[Receipt](../../database/source-revision-audits/bmc021-output-ac-845.json)
and [replay](../../scripts/check_bmc021_output_ac.py) isolate the
second original 0.1 µF coupling capacitor, 100 kΩ input, 200 kΩ
feedback and 1 kΩ series output. The author expressly permits
omitting the limiter branch, so this test is the omitted-branch
configuration, not the fitted limiter. Three imposed source
resistances, three loads and eight frequencies give 72/72
comparisons at the 10 µV/V guard (maximum 6.0 µV/V). Omitting the
coupling capacitor produces 1.716 V/V error. Actual amplifier,
limiter device dynamics and electrical I/O remain unqualified.

## Forced optional limiter branch (CP846)

[Receipt](../../database/source-revision-audits/bmc021-forced-limiter-846.json)
and [replay](../../scripts/check_bmc021_forced_limiter.py) isolate the
original parallel 200 kΩ feedback and back-to-back Zener/200 kΩ
branch. Post-capacitor voltage is explicitly forced; hypothetical
total branch drops of 5.5, 5.8 and 6.1 V are not 1N4733 I/V models.
Both open and conducting configurations match the independent
finite-gain KCL solution in 54/54 tested combinations (1 nV guard);
12 exact-transition cases remain refused. Replacing the series
200 kΩ limiter resistor by 100 kΩ yields 0.636 V error. The author
permits omission (CP845) and the actual fitted configuration,
diode dynamics and module fidelity remain unknown.

## Family-typical bounded diode load line (CP848)

[Receipt](../../database/source-revision-audits/bmc021-bounded-diode-848.json)
and [replay](../../scripts/check_bmc021_bounded_diode.py) reuse the
previously reviewed [onsemi 1N914/1N4148 family data sheet](https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf)
with its exact SHA-256 and pinned typical low-current graph readings.
The independent finite-gain load-line calculation selects only a
unique graph segment, then compares the same branch in ngspice.
Ten current-domain cases match at 10 nV/1 pA; six cases with no
unique in-range segment and one exact-zero branch remain refused.
The opposite diode is imposed open. The BMC021 source names
1N4148 generically; the reviewed onsemi 1N4148-T50R is a conditional
family candidate, not a fitted-part or switching-model qualification.
No physical fidelity or complete graph assertion is made.
