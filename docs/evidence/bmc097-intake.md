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

CP725: each precision half-wave orientation is tested in its forced
active and bypass states. The feedback resistor senses the rectified
node, not the raw op-amp output. Only imposed voltage values from the
previously pinned typical 1N4148 family graph at 10 and 50 µA are used
to exercise the topology; those currents are not assumed to be actual
branch currents. Actual ngspice with explicit finite-gain ideal amplifier,
two source resistances, two loads and signed nonzero inputs agrees
with the independent conditional branch equations in 96/96 cases
(worst 10.94 µV). Sixteen zero-input branch choices are explicitly
refused rather than claiming exact zero or physical switching. Moving
feedback before the output diode changes the observed output by 0.352 V
for either direction. Actual diode I–V, crossover, saturation, board
polarity and physical qualification remain unknown.

CP726: under an explicitly mathematical ideal half-wave hypothesis,
exercise original schematic-labeled positive and negative outputs,
their 1 kΩ series resistors, all four independent return-jack normal
masks, sign-valid and wrong-polarity patched returns, three returned
voltage pairs and two receiver loads. The normalized path adds the
return's 100 kΩ loading, while an independently patched path uses the
explicit 1 kΩ hypothetical external source. The ideal B-source sign
filters and finite-gain sum in ngspice match independent loaded
equations in all 120 cases (worst 14.71 µV). Swapped normal, always-normal
and bypassed sign filter mutants each materially differ.
The ideal mathematical zero does not fill the 16 refused zero-state
physical diode branches from CP725, nor resolve the source position
conflict, actual jack switching, installed device or physical behavior.

CP727: original generic mathematical ideal route with two DC inputs,
one FOH AC coupling state, two independent return inputs and exact
binary patch-mask controls. Fixed hypothetical 1 kΩ sources, 100 kΩ
receivers, original nominal input/series values, 48 kHz and ±0.1 V
signal bounds. Actual compiled Vult JS and native execute 8,192 frames
with all four patch masks and nine independent observations (73,728
scalar comparisons per host). Worst native error 15.22 nV versus
separate equations; sign guards, reset/repeat/partition and invalid-mask
refusal pass. Mathematical half-wave routing is not the actual diode
crossover or TL074/TL072 finite behavior and does not establish complete
original schematic, fitted board polarity or physical fidelity.

CP729: unlike the fixed imposed-voltage CP725 diagnostic, the active
rectifier output branch and bypass branch are evaluated with a
self-consistent conditional load-line current under the original
100 kΩ feedback/input and 1 kΩ series-output resistances. A separate
ngspice resistor/offset segment represents interpolation of the exact
25 °C family-typical 1–100 µA manufacturer graph; the opposite diode
is explicitly forced inactive and the amplifier gain is hypothetical.
60/60 supported combinations pass the selected-current-segment and
voltage/current limits (worst 11.12 nV, 0.285 pA), while 30 below-graph,
6 above-graph and 8 zero-branch combinations are refused without numerical
output. A pre-diode feedback mutation is detected for both signs.
The original 16 CP725 zero-state refusals are preserved. No actual
reverse leakage, diode switching waveform, fitted manufacturer model,
physical board or complete hardware qualification follows.

CP730: re-obtained the exact TI [TL072](https://www.ti.com/lit/zip/SLOJ067)
and [TL074](https://www.ti.com/lit/zip/SLOJ068) single-section family
macros, keeping their original POLY engine refusal separate. Translate
only the two exact linear POLY statements as in previous diagnostics.
Under CP729's selected nominal graph segments and forced inactive
opposite diode, two models and two rails (±15 V nominal, ±12 V separate
extrapolated diagnostic), 208/240 cases meet 1 mV output, 0.1 µA current
and strict 10 pA selected-segment membership guards. The remaining 32
all refuse the selected segment on positive bypass inputs at 0.1, 0.5,
1 and 5 V. All remain explicit even though voltage and current
comparison limits pass (worst 73.93 µV and 3.814 nA).
The 44 prior unsupported-domain/zero cases are not attempted.
A current crossing a graph knot is not by itself a physical failure;
separate adjacent-segment verification is needed without relaxing bounds.
No actual fitted diode, switching, package, power, or hardware qualification.

CP731: investigate all 32 prior selected-segment refusals without
changing voltage/current/segment limits. Candidate currents for 24
interior nominal graph knots move into the immediately lower adjacent
segment. Independently re-solving only that bounded segment recovers
all 24, worst loaded output deviation 6.505 µV and current deviation
0.294 nA relative to the conditional hypothesis. The other eight at
the 1 µA lower graph endpoint remain explicitly refused; no extrapolation
or forced zero is permitted. CP730's original 32 single-segment
refusals and CP729's 44 out-of-domain/zero refusals remain recorded.
No actual diode curve, switching or hardware equivalence follows.

CP733: independent held-out deterministic mixed PWL signal (not music)
drives the three original nominal input branches and both return
signals under each fixed patch mask. Actual ngspice ideal sign-filter
sources, explicit resistive loading and finite-gain sum stages provide
an independent comparison, with the AC coupling capacitor solved by
ngspice rather than the compiled recurrence. All four fixed return
masks pass 4,800 frames and nine outputs each (172,800 observations per
actual compiled JS/native host); worst native error 17.46 nV. The
zero-crossing sign filter is a mathematical ideal only; no diode graph
below-domain interpolation, actual switching waveform, original fitted
part or native hardware qualification follows.

CP734: the independently verified BMC097 page 4 BOM annotation links
the same Tayda PJ-323M candidate orderable as BMC103 and BMC094,
quantity eight. The exact A-2557 drawing indicates contacts 3 sleeve,
4 tip, 5 normal with closed pair 4/5. The original source's two visible
functional return normals are POSOUT-to-POSRET and NEGOUT-to-NEGRET
(after the first 1 kΩ output resistors). No native numbered contacts,
actual footprint mapping, fitted switch continuity or real polarity
has been inferred from the vendor drawing.
