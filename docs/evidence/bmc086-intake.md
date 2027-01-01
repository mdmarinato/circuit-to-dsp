# BMC086 diode high-pass VCF: original source intake

The [author's project page](https://www.bartonmusicalcircuits.com/diodehp/index.html)
links the six-page
[construction document](https://www.bartonmusicalcircuits.com/diodehp/documentation.pdf).
CP772 pins both exact source hashes. No original artwork or
demonstration audio is redistributed.

The page-2 drawing contains four eight-diode columns (32 1N4148),
four 0.047 µF series capacitors and four unity buffers, an
inverting audio input sum with 470 kΩ inputs and 100 kΩ / 100 pF
feedback, a C100K resonance potentiometer, and a separate
10 µF-coupled final inverting 100 kΩ/470 kΩ section with
1 kΩ output resistor. The cutoff is a 100 kΩ/100 kΩ summing
network with 22 kΩ feedback, followed by a 100 kΩ/100 kΩ
inverter imposing opposite diode-column end voltages.
Two TL074 packages are specified, but duplicate unit pin
numbers alone do not identify the original package assignments.

Three original source limits are explicit:

* The project page describes compatibility with ±12/±15 V;
  the parts-list note says ±15 V was untested and offers
  120 kΩ or 150 kΩ FREQ-wiper resistor options. Neither is
  selected as an actual fitted value.
* The usage prose refers to two cutoff CV inputs, while the
  schematic shows one CVIN wirepad and the BOM specifies
  only three jacks (audio in, CV in, out).
* The prose calls the audio input AC coupled; the original
  entry wirepad goes directly through 470 kΩ to the first
  summing amplifier with no series capacitor drawn there.
  Later coupling capacitors do not establish DC blocking at
  the entry amplifier itself.

Actual PDF graph/convert return HTTP 422 and page-2 review
returns HTTP 200 with `needs_review`. The recorded case is not
a complete native netlist, playable hardware clone, or
physical measurement. The RF/analog source limits and optional
construction alternatives remain separate.

CP773: actual isolated entry sum using the original direct 470 kΩ
input resistor, 470 kΩ forced resonance return, 100 kΩ/100 pF
parallel feedback and loaded C100K divider connected to an
independently imposed **pre-series-resistor** output. Four
normalized input/return drives, four electrical fractions, three
source impedances and eight frequencies give 384/384 ideal finite-
gain ngspice AC comparisons. Twelve separate DC conditions match,
including a +1 V direct entry yielding −0.21276595 V at the first
amplifier. This supports the visible DC entry connectivity, not
a claim of DC transmission through the downstream series caps.
Omitting the feedback capacitor changes the response by
0.1665 V/V at 20 kHz. Actual C-pot taper, TL074 physical behavior
and the real closed resonance loop remain unresolved.

CP774: actual DC comparison of the loaded B100K FREQ and B100K
CCV pots, the one visible CVIN wirepad, 22 kΩ feedback mixer,
and the separate unity inverter. Six independently imposed
electrical fraction pairs and three CV voltages are tested for
each of the four documented rail/resistor choices: nominal
12 V / 100 kΩ, and untested 15 V / 100, 120 or 150 kΩ.
All 72 finite-ideal DC cases agree with independent loaded
equations. At maximum FREQ alone the lower output is about
−2.64 V for the 12 V drawing, versus −3.30, −2.75 and
−2.20 V for the three 15 V branches. No one option is exactly
identical in this diagnostic; actual fitted part, loading and
source calibration are unresolved. Replacing the second
100 kΩ feedback with 22 kΩ changes a boundary voltage by
2.9172 V. No undocumented second CV input is added.

CP775: all four eight-diode columns retain their center taps and
DC-open audio coupling capacitors. Apply the 72 previously
measured ideal cutoff output pairs as independent forced boundaries.
The exact onsemi low-current 25 °C family-typical graph is bounded
to its 1–100 µA observations, using only a selected forward
segment per diode. Twenty-two conditions are supported and all
22 match the 28 internal node voltages and four column currents
within unchanged segment/numerical guards (worst 7.8e-16 V).
Fifteen nonforward, eleven below-domain and twenty-four
above-domain conditions are refused without numerical output.
Bypassing one of the 32 diodes changes a center-tap voltage
by 0.184 V. This is not the actual TL074 drive current,
reverse leakage, fitted diode behavior or a nonlinear response.

CP776: isolate the four buffered 0.047 µF high-pass sections and
10 µF-coupled readout with finite ideal gain. For each of the
22 supported CP775 biases, impose the explicitly selected
incremental resistance at all 32 diode positions, with
both control endpoints AC grounded. The independent reference
reduces each center tap to two four-resistor strings in
parallel (2r), while ngspice retains all 32 resistors.
Eight frequencies and two hypothetical output loads yield
352/352 complex comparisons across ten probe nodes, with worst
8.90e-15 V/V. Altering the fourth coupling capacitor from
0.047 to 0.47 µF changes a response by 0.3503 V/V.
All 50 previous graph refusals are retained, not linearized
outside the selected domain. Lossless full data is paired with
a hash-bound compact receipt. This is normalized small-signal
AC, not a fitted physical diode law or actual closed resonance.

CP777: actually close the visible **pre-output-resistor** resonance
feedback in the previously selected finite-ideal linearized
signal model. The independent reference derives the loop return
from the four cascaded HP stages and two inverting amplifiers;
four electrical resonance fractions and eight frequencies
for the 22 supported bias conditions give 704/704 complex
comparisons at four nodes. Worst error 2.06e-14 V/V;
the minimum sampled absolute return denominator is 0.1061.
Moving the resonance feedback pickoff to the post-1 kΩ output
changes the forced ideal result by 1.311 V/V. Fifty earlier
bias refusals remain excluded and explicitly retained. The
finite sampled frequency denominator is not a general stability
proof, transient waveform, saturation, self-oscillation or
limit-cycle validation of the real nonlinear circuit.

CP779: reconcile all visible nominal components against the exact
independently extracted BOM: 13 resistors, 12 capacitors,
32 diode positions, three pots and two TL074 packages. Every
eight-diode string, four center taps, feedback and capacitor
polarity, pot terminals, repeated signal pin groups and both
power-pin pairs are recorded. There are 161 logical terminal
incidences for the visual Eurorack variant, excluding off-panel
jack contacts. The package membership of individual repeated
op-amp pin groups and the numbered ten-pin connector mapping
are unavailable, so functional review does not create native
designators or PCB contacts. Mutations detect missing diode,
wrong follower feedback, post-output resonance pickoff,
reversed output coupling capacitor and header return change.
Actual native ground-fill continuity and physical fidelity
remain unverified.

CP780: independent characteristic polynomial and six-state matrix
pole diagnostic for the finite-ideal linearized closed loop.
The first amplifier low-pass state, four HP companion states
and output coupling state are all represented. Of 88
supported-bias/resonance combinations, 66 nonzero-resonance
raw polynomial root comparisons meet the fixed scaled
1e-5 matching guard. All 22 zero-feedback cases have four
exactly repeated stage poles; the raw expanded polynomial
is ill-conditioned and those 22 numeric root refusals
remain documented. Separate algebraic factorization finds
the exact repeated pole multiplicity and agrees with the
independent state poles in 22/22 under unchanged limits.
All bounded ideal states are on the negative-real side of
the guard. A deliberately reversed first-state decay at 50%
resonance produces a positive real pole and fails agreement.
This analytical result does not qualify the real TL074
macro, nonlinear diode loop stability, startup, saturation,
physical oscillation or any of the 50 excluded bias states.

CP781: actual offline ngspice PWL transient of the finite-ideal
closed loop, independent six-state matrix exponentiation with
exact first-order-hold input. Three segment-derived resistance
values spanning the supported set, three resonance fractions,
8,192 samples at 192 kHz and four probes: all nine tests
pass (294,912 scalar comparisons), worst 0.732 µV under the
explicit 20 µV guard. Changing the feedback pickoff to the
post-series output alters the actual transient by 14.57 mV.
Exact trace hashes are recorded; the stimulus is engineering
ramps and holds, not a physical or musical demonstration.
Actual diode saturation, native TL074 dynamics, real loop
stability and all 50 excluded graph bias conditions remain
unqualified.

CP782: original generic six-state fixed-profile FOH update
generated into Vult, compiled and executed in both JavaScript
and native C++ hosts. Nine explicitly bounded resistance/
resonance profiles, all using the CP781 engineering stimulus
at 192 kHz, give 294,912 scalar comparisons per host.
Maximum JS deviation is 1.842e-11 V and native binary32
1.234 µV under the same 20 µV comparison guard. JS split/
repeat and fresh native process repeats are exact; the native
runner rejects an out-of-range sample. Fixed coefficients
are not arbitrary real-time knob interpolation, an actual
plugin ABI or device callback qualification. No source music,
physical diode or whole-module equivalence is implied.

CP783: use **all five** previously unused supported incremental
resistance values for independent held-out PWL comparisons.
The engineering input combines unrelated low-amplitude
sines and ramps, with 9,600 samples at 192 kHz per fixed
profile. Actual ngspice transient and separately compiled
Vult JS/native hosts agree in 5/5 cases, 192,000 scalar
comparisons per host. Worst JS error 0.477 µV and native
0.473 µV under unchanged 20 µV guard. This extends the
fixed ideal numerical population without asserting arbitrary
control interpolation, realtime device timing, fitted diode
behavior or physical equivalence. All 50 prior graph
refusals are explicitly retained.

CP789: preserve the actual fixed-profile Vult source generation
for all 14 previously compiled and measured cases by archiving
their exact FOH coefficient arrays, profile identities, original
receipt hashes and source SHA-256. All archived profiles
recreate the exact previously compiled source bytes; an
independent matrix exponential recomputation separately checks
the coefficients with a numerical guard, without demanding
bit-identical BLAS arithmetic across platforms. Unknown
profiles still follow the mathematical generation path and
are not assigned a verified receipt. This preserves previous
evidence and avoids a machine-dependent source hash check.
