# BMC034 Switched Resistor VCF: original source boundary

The [author project](https://www.bartonmusicalcircuits.com/srv/index.html)
links [version 1.1](https://www.bartonmusicalcircuits.com/srv/documentation2.pdf),
which in turn links [updated version 1 documentation](https://www.bartonmusicalcircuits.com/srv/documentation1.pdf).
The earlier [version 1 file](https://www.bartonmusicalcircuits.com/srv/documentation.pdf)
has distinct bytes. All four source identities are
pinned in the [receipt](../../database/source-revision-audits/bmc034-intake-959.json)
and [replay](../../scripts/check_bmc034_intake.py). The
linked version 1 document adds an author warning about
a missing negative-supply filter ground connection on
the first PCB and a corresponding jumper; installed
board continuity is unknown. Graph and convert refuse
all three original PDFs with HTTP 422; review is not
complete connectivity proof.

Version 1.1 adds 47 kΩ to the internal clock normal,
changes the frequency summing feed from 100 kΩ to
180 kΩ and removes the 4.7 kΩ lower track feed. Both
drawings place CT at comparator plus pin 12 and the
frequency sum at minus pin 13; the crossing in version
1.1 has no junction. The version 1.1 FMOD drawing shows
A100K but the BOM retains three B100K and one A100K
tracks, without a fitted part identification. Version 1
filter integrator capacitor drawing 22 nF differs from
20 nF BOM; version 1.1 lists 22 nF. The author describes
two filter channels but shows only channel 1 in detail.
No second numbered channel is inferred, no actual DG202
switching or whole-circuit DSP is qualified.

## Partial visible connectivity of both revisions (CP960)

[Receipt](../../database/source-revision-audits/bmc034-visible-connectivity-960.json)
and [replay](../../scripts/check_bmc034_visible_connectivity.py)
retain 139 visible logical incidences for each clock
revision and the single detailed filter drawing. The
LF347 roles preserve CT on pin 12 and the control
threshold on pin 13. The original 47 kΩ clock normal
change and different frequency summing feed are kept
separate. DG202 pins 1/2/3 and 14/15/16 appear in the
two drawn switch sections; pins 8/9 are named as
controls only in the author text. The other switch
signal contacts and pin 12 are not drawn. Only TL072
power contacts are visible; the other filter is not
duplicated or assigned by assumption. The first PCB
ground-jumper population and external connector
numbered assignments remain unresolved.

## Revision-specific frequency control paths (CP961)

[Receipt](../../database/source-revision-audits/bmc034-frequency-controls-961.json)
and [replay](../../scripts/check_bmc034_frequency_controls.py)
retain version 1's 4.7 kΩ negative track-end feed and
100 kΩ frequency wiper feed, versus version 1.1's
direct negative end and 180 kΩ frequency feed. The
common 100 kΩ FMOD feed and feedback are unchanged.
Five independent electrical fraction profiles, four
signed CV voltages and two forced rail magnitudes give
80/80 finite ideal DC comparisons, maximum 7.11e-15 V.
Four ideal requested thresholds are at or beyond the
forced supply magnitude; these are necessary physical
headroom refusals, not successful LF347 states. The
electrical fractions do not certify actual A/B tapers
or the physical control response.

## Changed clock normal and independent external port (CP962)

[Receipt](../../database/source-revision-audits/bmc034-clock-normal-962.json)
and [replay](../../scripts/check_bmc034_clock_normal.py)
separate the original direct internal-clock normal
from the version 1.1 47 kΩ series normal into the
unchanged 100 kΩ CT return. The normalled DC ratio
changes from one to 100/147 (0.680272). Three
imposed jack states, three independent source pairs,
three external source resistances and two revisions
give 54/54 comparisons at 100 nV/A. The open case
retains the CT ground reference; external insertion
does not load the disconnected internal branch.
The contact states and voltages are imposed, not
evidence of actual physical jack mapping, transition
behavior or LF347 input and oscillator dynamics.

## Forced Schmitt boundary and ideal slope budget (CP963)

[Receipt](../../database/source-revision-audits/bmc034-schmitt-boundary-963.json)
and [replay](../../scripts/check_bmc034_schmitt_boundary.py)
retain the 1 kΩ triangle feed, 2.2 kΩ feedback and the
author's 3.3 kΩ alternative for nominal ±15 V, with
the integrator's 470 Ω and 1 nF. Six imposed square
levels and three offsets around the analytic crossing
give 36/36 passive Schmitt-node comparisons at 100 nV.
The ideal integrator slope for a 10 V square level is
21.28 V/µs; the hypothetical symmetric oscillation period
is 0.855 µs or 0.570 µs, not an actual measured period.

The pinned [TI LF347 candidate document](https://www.ti.com/lit/ds/symlink/lf347.pdf)
is the **December 2026** edition SLOS013D: 8 V/µs
minimum and 20 V/µs typical in its specific unity-gain
±15 V fixture. Twelve forced cases exceed that typical
value. This is a candidate inquiry, not a hard maximum,
an oscillator simulation, or a claim that the older
2015/2022 installed part has the same specifications.
Actual saturation, recovery, switching and frequency
remain unqualified.

## Fixed joint switch-state filter AC (CP964)

[Receipt](../../database/source-revision-audits/bmc034-fixed-filter-ac-964.json)
and [replay](../../scripts/check_bmc034_fixed_filter_ac.py)
preserve the single visible filter's differential
high-pass section, two integrators, resonance track and
three output series resistors. Both 20 nF BOM and
22 nF drawing alternatives are retained. The permanent
470 kΩ path remains present with the switched 1 kΩ
parallel path; the imposed joint state is open or
closed with hypothetical constant 0, 100 and 400 Ω
switch resistance. Three electrical resonance fractions,
two independent output-load triples and nine frequencies
give 432/432 finite ideal complex comparisons of all
six internal/loaded outputs at 100 nV/V (maximum
2.80e-14 V/V). This is not a modulated clocked filter
or a DG202 model; no unshown second channel is inferred.

## Switch family candidate timing boundary (CP965)

[Receipt](../../database/source-revision-audits/bmc034-switch-candidate-965.json)
and [replay](../../scripts/check_bmc034_switch_candidate.py)
pin the [Vishay DG201B/DG202B manufacturer document](https://www.vishay.com/docs/61554/dg201b.pdf)
(Rev. B, September 2026). This is an improved-family
**candidate**, not the author's installed DG202CJN.
The original manufacturer and distributor-hosted
document URLs returned HTTP 503; no equivalent part
is substituted. The candidate 16 pin roles match the
visible/prose names, but the five unshown board contacts
remain unknown, including the candidate NC pin 12.

At its nominal ±15 V fixture the DG202B is normally
open with high minimum 2.4 V, low maximum 0.8 V and
turn-on/off maxima of 300/200 ns. The ideal symmetric
±15 V profile from CP963 has a half-period of 284.85 ns,
below the candidate maximum turn-on time. This is a
conditional timing-budget concern, not the actual
oscillator frequency or installed switch timing.

## Imposed synchronous switching and held-input conductance (CP966)

[Receipt](../../database/source-revision-audits/bmc034-clocked-conductance-966.json)
and [replay](../../scripts/check_bmc034_clocked_conductance.py)
compare a single visible filter under synchronized
imposed switch pulses to an independent exact ideal
state transition. With the input held during each
period, both integrator equations scale with the same
integrated conductance. At 25% duty with hypothetical
100 Ω on-resistance the fixed equivalent is
1/(1/470 kΩ + 0.25/1100 Ω) ≈ 4.359 kΩ,
not an average resistance.

Three duties, two resonance fractions, 32 periods
at an imposed 100 µs period and 64 observations per
period give 6/6 cases: after the first measured anchor,
31 propagated two-state period ends agree within
2.09 µV (20 µV limit). A midpoint input change
invalidates the held-input assumption by 2.055 mV.
No calibrated oscillator frequency, real switch
transitions, leakage or second channel is inferred.

## Revision-specific board rendering and repair warning (CP967)

[Receipt](../../database/source-revision-audits/bmc034-board-renderings-967.json)
and [replay](../../scripts/check_bmc034_board_renderings.py)
record the author board renderings on page 6 of the
linked version 1 and version 1.1 PDFs. The 36 visible
fixed resistor values in the latter match its BOM,
and both rendered IC and jack footprints remain
distinct. The version 1.1 render labels both FREQ and
FMOD A100K and both resonance tracks B100K, confirming
the schematic's labels but conflicting with the
one-A/three-B BOM. Version 1 labels FMOD B100K.
The linked version 1 repair overlay marks the negative
rail filter capacitor ground connection to the FMOD
left rendered pad. The actual repair and fitted taper
remain unknown. The 93 × 47 mm rendering is not
a native copper netlist or continuity measurement;
the unshown numbered second-channel connectivity
remains unqualified.
