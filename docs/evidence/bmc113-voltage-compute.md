# BMC113 Voltage Compute

Original [author page](https://www.bartonmusicalcircuits.com/4hp/voltcompute/index.html)
and [four-page documentation](https://www.bartonmusicalcircuits.com/4hp/voltcompute/documentation.pdf)
are pinned in the [intake receipt](../../database/source-revision-audits/bmc113-intake-1019.json).
The six outputs are LOW, HIGH, +SUM, -SUM, A-B and ABS_DIF.
The p2 drawing uses a 200 kΩ direct feed, 100 kΩ half-wave
feed and 100 kΩ feedback at the absolute-value recombiner.
The prose describes unity absolute difference; literal gain
must be tested independently, not silently normalized.
The raster source is refused for graph and conversion (HTTP 422);
fitted devices, jack numbers, physical headroom and timing
are not verified. Source artwork and audio are not redistributed.

### CP1020 — literal six-output and spare roles

The original p2 drawing contains 150 logical terminal incidences:
24 resistors, eight capacitors, six diode symbols, ten amplifier
sections including the grounded spare follower, eight three-contact
jack symbols, six supply pin roles and 14 drawn power connector
positions. BOM resistor and capacitor quantities agree. The input
jack symbols show grounded normal and sleeve roles; output normal
contacts are open in the drawing. HIGH and LOW diode polarities
are opposite. The package-role groups derive from visible
section numbers, not actual PCB assignment; numbered physical
jack pins remain unknown.
[Receipt](../../database/source-revision-audits/bmc113-visible-connectivity-1020.json).

### CP1021 — simultaneous finite arithmetic outputs

The literal -SUM, +SUM and A-B paths with 100 kΩ feeds,
feedback and 1 kΩ output series resistors are exercised with
five imposed voltages per input and two load choices.
All 50 finite-memoryless-amplifier SPICE cases agree at
six nodes (worst 54.1 pV against 10 nV). Eight raw
amplifier outputs exceed the nominal ±12 V rail and
remain necessary rail refusals despite the numeric match.
Actual TL074 loading, swing and downstream rectifier
input are not established.
[Receipt](../../database/source-revision-audits/bmc113-arithmetic-dc-1021.json).

### CP1022 — literal ABS_DIF magnitude discrepancy

The drawn rectifier has unity half-wave gain but its recombiner
uses the direct difference through 200 kΩ and the half-wave
node through 100 kΩ, with 100 kΩ feedback. The literal ideal
result is `abs(A−B)/2`, not the prose unity absolute value.
Independent finite-gain nodal equations and SPICE agree for
36/36 forced nonzero difference/drop/load cases (worst
2.67e-15 V or A). The largest finite-model deviation from
half-magnitude is 0.276 mV; six exact transition branch
choices are refused. The actual fitted diode, output voltage
and any undocumented PCB correction are not inferred.
[Receipt](../../database/source-revision-audits/bmc113-abs-difference-1022.json).

### CP1023 — forced selector branch current refusals

In each HIGH/LOW circuit a conditional single winning amplifier
and forced diode drop can reproduce the nominal selector node.
Independent SPICE matches all 72 cases numerically, but
12 require current opposite to the selected diode orientation
under the imposed output load and source pull resistor.
They are kept as functional refusals, not clipped or treated as
correct selectors. Twelve equal-input branch choices are also
refused in this single-branch model. Actual losing-amplifier
overload, current sharing, diode I–V and switching are not included.
[Receipt](../../database/source-revision-audits/bmc113-selector-states-1023.json).

### CP1024 — passive both-open selector alternative

The twelve CP1023 reverse-current cases are independently
replayed with both selector diodes imposed open. All 12
pass the pull/series/load voltage-divider comparison. In each
case the amplifier input error direction is consistent with
both diodes off; the passive jack level deviates by up to
3.919 V from the nominal unloaded max/min result.
This is a conditional passive branch, not a fitted amplifier
saturation/leakage proof. The earlier twelve functional refusals
remain in the source evidence.
[Receipt](../../database/source-revision-audits/bmc113-selector-open-1024.json).

### CP1025 — conditional zero-current load boundary

For a negative HIGH (positive LOW) selected node magnitude
`m`, the required forward branch current vanishes when
`Rload=100k*m/(12−m)−1k`. With three imposed winner
magnitudes and two drops, 24 holdouts at 99%/101% of
each computed boundary agree numerically and classify the
correct current direction. Twelve below-boundary cases are
refused. Conditional zero-current load spans about 19 kΩ to
199 kΩ; this is not a physical required load specification
or diode switching guarantee. Previous refusals remain.
[Receipt](../../database/source-revision-audits/bmc113-selector-load-boundary-1025.json).

### CP1026 — grounded inputs and external source loading

The two drawn grounded input normals and simultaneous arithmetic
paths give a finite coupled input admittance. All 48 independent
SPICE cases (four input connection masks, four source pairs and
three source resistances) agree with the two-node admittance
solution; maximum error 47.53 pV. Disconnected inputs are
explicitly tied to the drawn ground normal, not assumed floating.
Actual numbered jack contacts, finite input impedance of the
other amplifiers and complete six-output behavior remain unverified.
[Receipt](../../database/source-revision-audits/bmc113-input-loading-1026.json).

### CP1027 — joined arithmetic and absolute difference

The rectifier is now connected to the raw A-B amplifier node,
not its series-resistor output jack. With explicit forced
nonzero rectifier states, six input pairs, three diode drops
and two external loads, all 36 independent SPICE comparisons
at thirteen nodes/current observations agree against the joined
finite-gain equations (worst 24.28 pV or A).
The drawn half-magnitude ABS_DIF remains, with no unity
correction applied. Earlier rail and exact-transition refusals,
selector limitations and actual device loads remain distinct.
[Receipt](../../database/source-revision-audits/bmc113-joined-arithmetic-1027.json).

### CP1029 — conditional generic selector with both branches

A distinct static diagnostic includes both selector amplifiers,
explicitly bounded memoryless at the nominal ±12 V rail, and
the repository's generic silicon Shockley junction (not a
fitted 1N4148). Independent scalar KCL matches 60/66
ngspice cases within 20 µV (worst 0.182 µV); six exact
DC points were missing in ngspice and are retained as
numerical refusals. Thirty cases include equal inputs, not
a single-winner tie assumption. Original reverse-current
and transition refusals remain. No actual TL074 saturation,
headroom, diode charge or physical timing is implied.
[Receipt](../../database/source-revision-audits/bmc113-generic-selector-1029.json).

### CP1030 — equivalent numerical selector stamp

The same explicitly bounded memoryless amplifier is represented by
a unity transconductance, an internal gain resistance (100,000 Ω),
and a clamp controlled by the resulting voltage, instead of a
direct high-gain behavioral expression. All 66 identical conditions
now provide exact real DC points and match the independent scalar
KCL (worst 0.182 µV, unchanged 20 µV limit). The six missing
points are recovered only under this alternate numerical stamp;
the original CP1029 refusals remain. This does not qualify
actual amplifier dynamics, diode charge or physical max/min.
[Receipt](../../database/source-revision-audits/bmc113-selector-stamp-1030.json).
