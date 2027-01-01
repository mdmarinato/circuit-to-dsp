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
