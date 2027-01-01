# BMC053 Four-Quadrant Multiplier and Panner

- [Author project](https://www.bartonmusicalcircuits.com/4qmp/index.html).
- [Original revision 1](https://www.bartonmusicalcircuits.com/4qmp/documentation.pdf), 2017-08-27.
- [Original revision 2](https://www.bartonmusicalcircuits.com/4qmp/documentation2.pdf), 2022-02-26.
- [Receipt](../../database/source-revision-audits/bmc053-intake-929.json) and [replay](../../scripts/check_bmc053_intake.py).

Both sources show separate positive/negative OTA paths, audio and
modulation coupling switches, offset input normalized to +5 V by
offboard jack wiring, separate outputs and a balanced difference
output. Revision 1 uses a DIP 13700, 4.7 kΩ audio feeds and 10 Ω
input shunts. Revision 2 changes the BOM to SMT 13700, the feeds
to 100 kΩ and shunts to 470 Ω while the drawing symbol still reads
NJM13700N. Do not combine the two revisions or infer fitted orderables.
Both drawings show eight 0.01 µF bypass symbols versus six in
their BOMs. Both graph/convert requests refuse the image schematic
(HTTP 422). Actual source contacts, OTA behavior, trimmer calibrations,
power and PCB are unqualified. No original art or demo recordings
are redistributed or downloaded as audio.

## Revision 2 literal visible role inventory (CP930)

[Receipt](../../database/source-revision-audits/bmc053-visible-connectivity-930.json)
and [replay](../../scripts/check_bmc053_visible_connectivity.py)
inventory 215 visible logical terminal incidences in the revision 2
drawing, including 38 fixed resistors (matches BOM), 14 capacitor
symbols (eight 0.01 µF rather than six BOM), eight pot/trim tracks,
ten amplifier sections, their six visible supply contacts,
twelve visible OTA contacts, PNP and diode symbol roles, regulator,
power connectors and wirepads. OTA diode-bias pins 2 and 15
are drawn open; pins 7–10 of the internal buffers are not
shown, so actual physical connections are not inferred. Repeated
TL074 section pin numbers are not a package allocation, and
unnumbered physical trim/transistor pin assignments remain
unqualified. This does not promote either revision to a full
netlist or physical model.

## Separate revision input network loading (CP931)

[Receipt](../../database/source-revision-audits/bmc053-audio-input-revisions-931.json)
and [replay](../../scripts/check_bmc053_audio_input_revisions.py)
impose the driven audio-buffer voltage and high impedance OTA
input nodes, preserving both loaded branches and the 100 kΩ
attenuator. Revision 1 uses 4.7 kΩ/10 Ω, revision 2 100 kΩ/470 Ω.
30/30 DC cases agree with ngspice within 100 nV. At an imposed
5 V and electrical midpoint, the wiper is respectively
0.2152 V/1.6693 V and each OTA plus input 0.457 mV/7.809 mV,
over 17 times different. These are passive conditional values,
not real OTA bias/loading, distortion, transconductance or a
calibration claim. The revisions remain separate.

## Common visible input coupling and bypass states (CP932)

[Receipt](../../database/source-revision-audits/bmc053-input-switches-932.json)
and [replay](../../scripts/check_bmc053_input_switches.py) preserve
both original 0.1 µF coupling capacitors and 100 kΩ returns,
with independent imposed shunts across the two coupling
capacitors. Four bypass states, two paired source impedances,
three independent/combined input vectors and nine frequencies
give 216/216 AC and 24/24 DC finite ideal comparisons at
100 nV or V/V. The DC-coupled cases close the intended bypass
contact; open cases block DC in this static boundary. Actual
toggle layout, switching transient and TL072 behavior remain
unqualified.
