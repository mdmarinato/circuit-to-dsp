# BMC101 Electret Microphone

- [Author project](https://www.bartonmusicalcircuits.com/microphone/index.html).
- [Original PDF](https://www.bartonmusicalcircuits.com/microphone/documentation.pdf),
  dated 2023-03-20, drawing on page 2, BOM on pages 3–4 and board images on page 4.
- [Receipt](../../database/source-revision-audits/bmc101-intake-889.json) and [replay](../../scripts/check_bmc101_intake.py).

The visible circuit biases an electret capsule through 33 kΩ, applies
a noninverting variable first gain and an inverting second gain with
back-to-back zeners, and provides audio, envelope and gate outputs.
The author links a [candidate microphone capsule](https://www.taydaelectronics.com/microphones/condenser-microphone-1-5k-ohm-1-5v.html).
The schematic contains two fixed 100 kΩ resistors absent from the BOM
and two fixed 10 kΩ resistors where the BOM lists one. The author
describes an approximate 5 V capsule supply from the 33 kΩ/100 kΩ
divider and a second stage gain of approximately −5; the actual loaded
bias and the literal 47 kΩ/10 kΩ ratio need distinct verification.
The BOM permits 1N4732, 1N4733 or similar zeners, so the fitted type
is not established. Offboard jack tip and sleeve roles are described,
but numbered physical contacts and trace continuity are not qualified.
Original graph and conversion refuse the image PDF (HTTP 422).
The source artwork and author sound samples are not redistributed;
no samples were fetched. No full DSP, electroacoustic capsule model
or physical fidelity is claimed.

## Literal visible contact review (CP890)

[Receipt](../../database/source-revision-audits/bmc101-visible-connectivity-890.json)
and [replay](../../scripts/check_bmc101_visible_connectivity.py) retain
103 logical terminal incidences: 16 resistors, nine capacitors, three
potentiometers, five diode/LED symbols, two capsule terminals, 14
numbered TL074 contacts, 10 Eurorack contacts, four alternate power
connector contacts and four wirepads. Gain contact 3 is explicitly
unconnected in the drawing; release contacts 1 and 2 are tied.
The visible zeners have their anodes joined; actual zener type and
capsule terminal behavior are not determined. The actual board
remap, offboard numbered jack contacts, and continuity are unqualified.

## Conditional loaded capsule bias (CP891)

[Receipt](../../database/source-revision-audits/bmc101-bias-891.json)
and [replay](../../scripts/check_bmc101_bias.py) impose a nonnegative
capsule current sink, not an electret model, at two forced local
rail voltages and eleven current settings. Seventeen eligible DC
cases pass against ngspice within 100 nV; five are refused because
the ideal capsule terminal would be negative. Unloaded divider
voltages are 9.0226 V and 11.2782 V at 12 V and 15 V respectively.
In this ideal boundary an exactly 5 V bias node would require a
negative capsule terminal; the author's approximate voltage is not
a calibrated model. Actual capsule current, acoustic response,
local supply voltage and fitted resistor population remain unknown.

## Conditional first gain and input coupling (CP892)

[Receipt](../../database/source-revision-audits/bmc101-gain-ac-892.json)
and [replay](../../scripts/check_bmc101_gain_ac.py) impose a source
at the microphone terminal with three source impedances, five
electrical gain-resistance fractions and nine AC frequencies.
94 of 135 finite ideal comparisons pass the 100 nV/V limit;
41 numeric refusals remain, maximum 258.2 nV/V. Maximum ideal
closed-loop gain is 455.545 V/V; this is not a large-signal
opamp result. Omitting the drawn 100 kΩ input return is rejected
rather than permitting an unconstrained DC input, despite its
absence in the BOM. No physical taper or capsule impedance is
inferred from the imposed fractions/impedances.

## Conditional second gain (CP893)

[Receipt](../../database/source-revision-audits/bmc101-second-ac-893.json)
and [replay](../../scripts/check_bmc101_second_ac.py) preserve the
0.1 µF coupling capacitor, 10 kΩ input, 47 kΩ feedback and 1 kΩ
audio output resistor. With the zener and envelope diode branches
explicitly imposed open, three source impedances, three output loads
and nine frequencies yield 81/81 finite ideal responses against
ngspice at 100 nV/V. The literal unloaded resistor ratio is −4.7,
not an exact −5. The open condition is not a qualification of
actual diode conduction, clipping, or TL074 response.

## Conditional envelope release (CP894)

[Receipt](../../database/source-revision-audits/bmc101-envelope-release-894.json)
and [replay](../../scripts/check_bmc101_envelope_release.py) initialize
the 4.7 µF envelope capacitor with the input diode imposed open.
Five electrical release-resistance fractions, three initialized
voltages and two output loads give 30/30 ngspice transient
comparisons (4,096 frames each, 20 µV limit). Ideal decay constants
span 4.7 ms to 4.7047 s; the wrong 100 Ω rather than 1 kΩ minimum
resistor changes the diagnostic by 0.697 V. This is not a diode
tracking, actual tapered pot, tantalum leakage, or hardware result.

## Conditional gate threshold (CP895)

[Receipt](../../database/source-revision-audits/bmc101-gate-threshold-895.json)
and [replay](../../scripts/check_bmc101_gate_threshold.py) retain
the 1 MΩ feed and 100 kΩ threshold track, with two forced local
rails, six electrical fractions and three explicitly imposed wiper
load states. All 36 DC comparisons pass 100 nV against ngspice.
The unloaded maximum threshold is one eleventh of the local rail;
actual comparator input loading, offset, transition behavior,
pot tolerance and physical gate thresholds remain unqualified.

## Conditional gate divider and indicator (CP896)

[Receipt](../../database/source-revision-audits/bmc101-gate-output-896.json)
and [replay](../../scripts/check_bmc101_gate_output.py) impose
comparator output voltage, gate and LED diode states, and output
loads. The visible 2.7 kΩ/2.2 kΩ gate divider and 10 kΩ LED current
resistor agree for 36/36 DC cases (100 nV or 100 nA absolute guard).
Six cases exceed a nominal 5 V gate output under the imposed
comparator output and drop assumptions; these are not assertions
about actual gate voltage. Physical TL074 output swing, diode
conduction, LED current and comparator switching remain unknown.

## Candidate zener test-current domain (CP897)

[Receipt](../../database/source-revision-audits/bmc101-zener-domain-897.json)
and [replay](../../scripts/check_bmc101_zener_domain.py) pin a
[Vishay candidate-family data sheet](https://www.vishay.com/docs/85816/1n4728a.pdf).
Its suffixed 1N4732A and 1N4733A nominal 4.7 V and 5.1 V values
are specified at 53 mA and 49 mA respectively. The original BOM
does not identify a fitted manufacturer or suffix.
With the post-coupling input explicitly bounded at ±15 V and
an imposed virtual summing node, the 10 kΩ input provides at
most 1.5 mA (10/10 independent ngspice current checks).
In the intended opposite-sign feedback state the parallel
feedback resistor consumes some of that budget. Neither
typical nominal test point establishes the actual low-current
reverse/forward pair voltage. No physical clipping voltage,
opamp swing, capacitor transient, or fitted diode is inferred.

## Equivalent finite ideal gain-stamp conditioning (CP899)

[Receipt](../../database/source-revision-audits/bmc101-gain-conditioning-899.json)
and [replay](../../scripts/check_bmc101_gain_conditioning.py) retain the
CP892 finite ideal transfer, feedback network, imposed source and
all 135 observations. The original single gain-1e9 dependent
source repeats 94/135, retaining 41 numeric refusals. Two
algebraically equivalent zero-output-impedance representations
(unit transconductance into 1 GΩ plus unity buffer, or unity
voltage source followed by gain 1e9) each pass 135/135 at the
unchanged 100 nV/V guard, worst 3.55 pV/V. A third cascade
(1e4 then 1e5) passes only 101/135. This isolates stamp-dependent
numerical behavior rather than changing the original finite gain,
tolerance, source population or physical circuit. Neither alternate
representation qualifies TL074 dynamics or hardware fidelity.

## Conditional joined gain-path AC holdouts (CP900)

[Receipt](../../database/source-revision-audits/bmc101-joined-ac-900.json)
and [replay](../../scripts/check_bmc101_joined_ac.py) connect the
two finite ideal gain stages using the literal second coupling
capacitor and feedback/input resistances. Both zener and envelope
diode branches are explicitly imposed open. Six electrical
gain positions, three new source impedances, three output loads
and nine holdout frequencies yield 486/486 ngspice comparisons
(1,944 node observations) against the independently composed
transfer, worst 46.7 pV/V at the unchanged 100 nV/V guard.
The conditioned equivalent ideal stamps do not erase the original
CP892 refusals or qualify the real capsule, TL074 bandwidth/headroom,
clipping, envelope, gate, or physical circuit.

## Candidate capsule manufacturer fixture (CP901)

[Receipt](../../database/source-revision-audits/bmc101-capsule-listing-901.json)
and [replay](../../scripts/check_bmc101_capsule_listing.py) pin the
[manufacturer's current condenser microphone listing](https://www.obopro2.com/products/microphone/microphone/).
The original author-linked seller's current [listing](https://www.taydaelectronics.com/condenser-microphone-1-5k-ohm-1-5v.html)
identifies SKU A-5010, candidate OBO-04FP-0A-1F0; the seller page bytes
were unavailable (HTTP 403), so this relationship is observed, not a
pinned fitted identity. The pinned manufacturer's table identifies
1.5 V test supply and 1.5 kΩ load, sensitivity −40±3 dB and dimensions
9.7 × 6.7 mm. The drawn ideal bias network instead has a 57.812 kΩ
Thevenin DC source and open voltage 9.023 V/11.278 V at imposed
12 V/15 V rails. The test fixture is not interchangeable with
this network. The load resistor is not a capsule DC resistance.
The full candidate PDF bytes were unavailable (manufacturer link
HTTP 404 and seller PDF HTTP 403). Actual fitted capsule current,
transfer, and acoustic sensitivity are not established.

## Bounded joined gain-path transient (CP902)

[Receipt](../../database/source-revision-audits/bmc101-joined-transient-902.json)
and [replay](../../scripts/check_bmc101_joined_transient.py) compare
an independently derived two-state exact first-order-hold (FOH)
solution to ngspice with the equivalent finite ideal gain stamps.
Four gain/source/load profiles and two bounded, synthetic input
stimuli yield 8/8 transient cases, 4,096 frames per case at 48 kHz,
four nodes, worst 3.51 nV against a 20 µV limit. Maximum internal
or output magnitude is 64.1 mV, below the imposed 250 mV diagnostic
guard. Both diode branches are explicitly forced open; this is not
evidence that real diodes remain nonconductive, or that the capsule,
TL074 dynamics, supply, or hardware behave identically.

## Compiled fixed ideal joined path (CP903)

[Receipt](../../database/source-revision-audits/bmc101-joined-vult-903.json)
and [replay](../../scripts/check_bmc101_joined_vult.py) generate the
CP902 fixed ideal two-state FOH model in Vult and compile executable
JavaScript and native C++ hosts. Both pass 8/8 profiles with
4,096 frames each, four nodes, 131,072 scalar comparisons per host;
native worst error is 157.9 nV versus the unchanged 20 µV guard.
JS block partition/reset replay and native repeated trace were
checked. The input guard is ±30 µV, with out-of-bound native input
refused. This is an imposed-source, fixed, forced-open diode
ideal digital path, not TL074, microphone, plugin ABI or hardware
qualification.

## Compiled ideal joined path, direct ngspice holdouts (CP904)

[Receipt](../../database/source-revision-audits/bmc101-joined-host-holdouts-904.json)
and [replay](../../scripts/check_bmc101_joined_host_holdouts.py)
compile both Vult hosts for three additional fixed electrical
gain/source/output-load profiles and two novel bounded synthetic
stimuli. Independently simulated ngspice transients, exact FOH,
JS and native agree for 6/6 cases, 98,304 scalar observations
per host. Native worst SPICE difference is 46.7 nV, maximum
internal/output magnitude 80.8 mV. Input and peak guards and
20 µV limit are unchanged. Both diode branches remain imposed
open, and actual parts, hardware, and plugin ABI remain unqualified.

## Conditional envelope forward-graph DC load lines (CP905)

[Receipt](../../database/source-revision-audits/bmc101-envelope-diode-905.json)
and [replay](../../scripts/check_bmc101_envelope_diode.py) reuse the
pinned [onsemi family data sheet](https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf)
and previously reviewed 1N4148 candidate typical low-current graph.
With imposed audio-buffer voltages and source resistances, the
literal 1 kΩ plus 1 MΩ release track, 4.7 µF hold capacitor,
and finite ideal output follower are exercised over 60 DC cases.
20 have unique bounded forward graph segments and all 20 agree
with ngspice at 10 nV/1 pA limits. 40 have no unique segment
and remain refused; no diode forward curve is extrapolated.
The candidate graph does not establish actual diode type, dynamic
charging, leakage, or real TL074 output impedance.

## Bounded envelope one-segment transient (CP906)

[Receipt](../../database/source-revision-audits/bmc101-envelope-segment-transient-906.json)
and [replay](../../scripts/check_bmc101_envelope_segment_transient.py)
initialize the hold capacitor inside each of the 20 previously
eligible candidate DC graph segments, once on either side of
its steady-state current. The constant imposed source gives
monotonic exponential motion toward equilibrium in the same
segment. All 40 transients (512 frames) agree with independent
ngspice at the 20 µV/10 nA transient guards; maximum voltage
difference is 0.225 nV. Every sampled diode current remains
inside its segment to the current guard. The earlier 40 DC
domain refusals remain; this is not evidence for cross-segment
attack, reverse leakage, junction capacitance or actual diode
switching.

## Translated TL074 candidate joined AC (CP907)

[Receipt](../../database/source-revision-audits/bmc101-candidate-ac-907.json)
and [replay](../../scripts/check_bmc101_candidate_ac.py) reuse the
pinned [TI TL074 model archive](https://www.ti.com/lit/zip/SLOJ068)
with the previously reviewed linear POLY translation. Two
independent amplifier sections at forced ±12 V/±15 V, five gain
fractions, two source impedances, two output loads and seven
frequencies yield 176/280 all-node comparisons against the
finite ideal path (824/1,120 individual observations).
104 row refusals remain at the established 0.1 dB/2° guard.
Both diode branches are explicitly forced open, ±12 V is a
model extrapolation diagnostic, and native POLY is not qualified.
Actual package dynamics, headroom, noise, clipping and hardware
are unqualified.
