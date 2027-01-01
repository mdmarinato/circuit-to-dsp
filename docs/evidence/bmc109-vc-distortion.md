# BMC109 VC Distortion

Original [author page](https://www.bartonmusicalcircuits.com/vcdist/index.html)
and [five-page documentation](https://www.bartonmusicalcircuits.com/vcdist/documentation.pdf).
Bytes are pinned in the [intake receipt](../../database/source-revision-audits/bmc109-intake-1003.json).
The p2 drawing shows two emitter-coupled 2N3904 pairs (four transistors)
but the p3/4 parts list omits these. The final noninverting amplifier
uses 220 kΩ feedback and 100 kΩ ground resistance, implying ideal
gain 3.2, rather than the p3 prose 2.2. Both pieces of evidence are
preserved; neither is silently corrected. P4 calibration and p5
optional modifications are distinct. The original mixed image PDF
requires review; graph/convert reject with HTTP 422. The actual
transistor/LED identity, trim settings and physical transfer are
not qualified. Author audio and artwork are not redistributed.

### CP1004 — literal dual signal and supply roles

The p2 drawing contains 173 logical terminal incidences: 36 resistors,
10 capacitors, four NPN symbols, four LED symbols, six potentiometer
tracks, six amplifier sections, four supply roles, seven wirepads,
and 14 connector positions. Resistor and capacitor populations agree
with the BOM; the four 2N3904 symbols do not have a BOM entry.
Both collector capacitors have positive sides toward the collectors,
followed by the differential stages. The opposing LEDs and output
feedback are distinct per channel. The balance trimpot end roles
are recorded from the drawing without numbering physical contacts.
Transistor package pins, fitted LED orderables, board continuity
and jack contacts are not verified.
[Receipt](../../database/source-revision-audits/bmc109-visible-connectivity-1004.json).

### CP1005 — literal final amplifier gain versus prose

The noninverting amplifier has 220 kΩ feedback and a 100 kΩ
ground leg. Ideal closed-loop gain is `1+220k/100k=3.2`;
with imposed clip-node voltages, infinite amplifier input impedance
and memoryless gain 100,000, all 15 DC cases match independent
SPICE (worst 13.09 pV, limit 10 nV). The output 1 kΩ series
and three external loads are included. At an imposed +2.2 V
clip node the unloaded amplifier output differs from the source
prose 2.2× ratio by about 2.1998 V. The discrepancy remains
unresolved physically; no actual LED drop, fitted gain, or
TL072 swing has been inferred.
[Receipt](../../database/source-revision-audits/bmc109-output-gain-1005.json).

### CP1006 — loaded manual gain and gain-CV tracks

Each 100 kΩ track contributes its electrical-fraction Thevenin
resistance; its wiper feeds the summing node through 220 kΩ or
82 kΩ with 120 kΩ feedback. The isolated memoryless finite-gain
model and SPICE agree in all 150 cases across five fractions per
track, three imposed CVs and two rails (worst 1.78e-15 V).
Two computed outputs are outside the nominal rail and are
retained as necessary rail refusals. Twenty-one outputs are
positive; this is not proof of transistor cutoff or a valid tail
current. Actual transistor and amplifier loading remain absent.
[Receipt](../../database/source-revision-audits/bmc109-loaded-control-1006.json).

### CP1007 — independent collector AC coupling and differential block

The two imposed collector AC sources drive original 10 µF
capacitors and equal 10 kΩ feed resistors. Independent finite-gain
complex equations match all 48 SPICE cases (four drive pairs,
12 frequencies from 0.1 to 40 kHz, five nodes; worst 19.8 pV/V).
The equal common-mode drive null is below 14.6 pV/V; deliberately
changing only one coupling capacitor to 1 µF produces a 0.808 V/V
common-mode leak at 1 Hz. Actual source impedance, collector
DC voltage, electrolytic bias, transistor balance and TL074
frequency response are not established.
[Receipt](../../database/source-revision-audits/bmc109-differential-ac-1007.json).

### CP1008 — explicit opposing LED branch conditions

The 22 kΩ/220 kΩ divider gives 10/11 of the forced driver voltage
when both LEDs are open. Fixed-drop branches at 1.6, 2 and 2.2 V
are imposed conditional states rather than an actual red LED model.
All 54 SPICE comparisons match the independent divider, diode
current and literal finite output gain (worst 19.71 pV; 10 nV
preset limit). Exact state selection at six transition controls is
refused. Thirty calculated loaded outputs exceed the prose nominal
5 V; this remains conditional, not measured clipping headroom.
[Receipt](../../database/source-revision-audits/bmc109-forced-clipping-1008.json).

### CP1009 — forced base loading of original input divider

The 100 kΩ/470 Ω input divider does not establish the base
voltage when transistor current is significant. With explicit
forced base currents 0–20 µA, three external source resistances
and five source voltages, all 75 DC cases agree with the
Thevenin calculation (worst 6.94e-18 V). The largest forced
shift from an unloaded input is 9.360 mV. Neither this current
range nor the resulting base voltage is a fitted 2N3904
operating point.
[Receipt](../../database/source-revision-audits/bmc109-base-loading-1009.json).

### CP1010 — finite collector balance track under forced currents

The 2 kΩ trimpot wiper is tied to the positive rail; the two
10 kΩ collector feeds therefore have resistance 10k+2k*f
and 12k−2k*f. All 70 forced collector-current SPICE cases
agree with independent voltage budget equations. The exact equal
voltage fraction is `(12k*Ib−10k*Ia)/(2k*(Ia+Ib))`.
Six of fourteen rail/current-pair cases have no unique or no in-track
solution. No extrapolated calibration is assigned; actual current
dependence on voltages and the author's square-wave feedthrough
calibration require measured or qualified device evidence.
[Receipt](../../database/source-revision-audits/bmc109-trim-budget-1010.json).

### CP1011 — conditional tail-current budget

CP1006's exact archived control voltages are retained, including
the two earlier rail refusals. Across three explicitly imposed
emitter voltages (−0.55/−0.65/−0.75 V), 450 conditional budgets
use `I=(Ve−Vcontrol)/22k`. All 72 independent corner SPICE
checks agree within 100 pA. At 117 combinations the current
is nonpositive (not a forward-tail condition); six rows repeat
the prior rail refusal. These are imposed endpoint voltages, not
a solved NPN base/emitter operating point or cutoff proof.
[Receipt](../../database/source-revision-audits/bmc109-tail-budget-1011.json).

### CP1012 — candidate onsemi 2N3904 pin roles and gain conditions

The exact previously reviewed [onsemi 2N3904 datasheet](https://www.onsemi.com/download/data-sheet/pdf/2n3904-d.pdf)
supplies candidate TO-92 E/B/C numbering for the four drawn
transistor roles; the omitted BOM still does not identify an actual
manufacturer or footprint. Its gain test rows start at 0.1 mA
collector current and VCE=1 V at 25 °C. Of 327 positive
tail-budget conditions not already rail-refused, 81 have even
the total forced tail current below 0.1 mA. Under forward
nonnegative collector/base currents the individual collector cannot
exceed that budget. No hFE is assigned below the documented test
or at a different VCE; this is not a measured operating point.
[Receipt](../../database/source-revision-audits/bmc109-candidate-bjt-1012.json).

### CP1013 — static authored NPN pair diagnostic

The existing repository's explicitly authored generic NPN reference
(IS=8e-15 A, BF=160, BR=3, no Early term) is exercised in
the source resistor topology, not assigned to the omitted BOM
devices. Independent nonlinear nodal equations include both B-E
and B-C currents and the loaded base, collector and emitter nodes.
All 72 SPICE comparisons agree across two rails, four imposed
control voltages, three trim positions and three input voltages
(worst 0.334 µV against 100 µV). No forward base-collector
bias was observed in this chosen domain; no actual device,
temperature, matching, calibration or dynamic claim follows.
[Receipt](../../database/source-revision-audits/bmc109-generic-pair-dc-1013.json).

### CP1014 — authored static-pair small-signal Jacobian

Using only the CP1013 authored static transistor parameters,
the independent nine-node complex nodal Jacobian includes both
junctions of each NPN, both collector loads, original capacitors,
differential stage and input divider. Across 12 fixed conditions
and six frequencies, all 72 cases match independent ngspice
(worst 0.374 µV/V against preset 200 µV/V). The original two
capacitors remain; neither transistor charge storage nor real
TL074 bandwidth is modeled. The comparison is a small-signal
diagnostic, not a physical distortion transfer or dynamic model.
[Receipt](../../database/source-revision-audits/bmc109-generic-pair-ac-1014.json).

### CP1015 — authored-pair FOH linearization transient refusals

An independent two-capacitor perturbation state derived from
the static BJT Jacobian is advanced at exact PWL sample
intervals and compared with nonlinear static ngspice. Three
profiles and two small synthetic amplitudes at 48 kHz give
4/6 comparisons within 20 µV across nine nodes, with two
0.001 V cases refused (worst 24.55 µV at the differential output).
The 0.01 V cases pass, so no monotonic physical amplitude
conclusion is inferred. Retain the two original refusals and
investigate conditioning/operating-point initialization separately.
No transistor charge storage or actual amplifier behavior was included.
[Receipt](../../database/source-revision-audits/bmc109-generic-pair-pulse-1015.json).

### CP1016 — independent exact perturbation deck replay

The same operating-point derivatives are now stamped as separate
controlled-current sources in ngspice with both original coupling
capacitors, rather than a nonlinear transistor deck. The
small-signal perturbation FOH model agrees for all six prior
4096-sample profiles (worst 6.73 pV). This isolates the exact
linearized state from the previous nonlinear simulation, whose
two original refusals remain. It does not establish the cause
of the nonlinear transient differences or actual device behavior.
[Receipt](../../database/source-revision-audits/bmc109-linearized-pair-replay-1016.json).

### CP1017 — compiled fixed perturbation state

The isolated authored pair linearized capacitor state is compiled
through actual Vult JS and native C++ for three admitted fixed
profiles, 4096 frames each, on four perturbation probes. All 49,152
scalar comparisons per host pass the unchanged 20 µV limit;
worst native error 24.63 nV and JS 17.86 fV. Replay/reset
and partition are exact for their respective hosts; the native
host refuses an outside-domain 20 mV input. This is not a
compiled nonlinear VCA/clipping module; both CP1015 refusals remain.
[Receipt](../../database/source-revision-audits/bmc109-linearized-vult-1017.json).
