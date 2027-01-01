# BMC075 Envelope Follower: original source boundary

The original [project page](https://www.bartonmusicalcircuits.com/envelope/index.html)
links the case-sensitive [build documentation](https://www.bartonmusicalcircuits.com/envelope/Documentation.pdf).
The lowercase URL returns 404; the author-linked PDF and page hashes
are pinned in CP735. The visible p3 input stage has 0.1 µF coupling,
A100K input level, 470 kΩ feedback and **100 pF** feedback capacitor.
The p5 BOM also says 100 pF, but p3 explanatory prose says 470 pF.
Both values remain documentary evidence; actual fitted value is unknown.

The source describes a peak track/hold envelope with transfer/reset
controlled by comparator thresholds and a separate dual-switch
discharge path to prevent hanging. Visible CD4066N power is 0 V VSS
and +12 V VDD (not the bipolar TL074 power rails).
The diagram labels transfer pins 8/9 control 6, reset pins 1/2 control
13, and discharge series paths 4/3 control 5 and 11/10 control 12.
The two hold capacitors and reset pulse capacitor are 0.1 µF; the
pulse shunt is 10 kΩ; smooth is A500K; gate trim B100K with diode
and 2.7 kΩ/2.2 kΩ divider. The p6 wiring text calls GO the tip of
the “ground jack”, while p2 describes a gate output and p3 visibly
shows GO after the gate divider. Preserve this conflict rather than
treating the output as ground. Actual native numbered routing,
populated components, switch state bounds, timing, gate output or
physical measurements remain unknown. Actual graph/convert paths
reject this raster schematic; the full-page review also returns 422 with 'Crop the scan to fewer labels.' No partial crop is treated as the complete original.

Replay: `python scripts/check_bmc075_intake.py --directory /path/to/exact/source`.

CP736: the original passive negative reference ladder (470 kΩ, 10 kΩ,
1 kΩ) and positive reference ladder (100 kΩ, 1 kΩ) are solved under
the nominal ±12 V source and separately identified hypothetical
11.4/12.6 V rail magnitudes. Three hypothetical comparator loads
(open, 1 MΩ, 10 MΩ) independently at each tap. Actual ngspice
81/81 matches independent conductance equations, with worst
1.67e-16 V difference. Nominal open-loaded taps are approximately
−0.274428 V, −0.024948 V and +0.118812 V, consistent with the
rounded prose. Wrong 100 kΩ middle ladder resistor differs by 1.848 V.
No actual comparator output saturation, switching threshold, pulse
timing or CD4066 state qualification is inferred.

CP737: input gain topology uses the input pot wiper directly at the
inverting node, with an upper electrical resistance segment (not a
fixed input resistor) and 470 kΩ parallel feedback capacitor. Test
both original documentation values, 100 pF and 470 pF, separately.
Actual ngspice finite ideal gain and an independent complex transfer
oracle, 1 mV excitation, eight non-grounded electrical fractions,
two hypothetical source resistances and eight frequencies,
yield 235/256 cases within 10 µV comparison limit and the separate
hypothetical 10 V magnitude guard. All 21 numerical refusals are
at electrical fractions 0.99 or 1; the source magnitude guard
remains satisfied, so these are finite-gain differences rather
than measured clipping. Thirty-two exact grounded-wiper endpoints
are explicitly refused as undetermined under the ideal-feedback
hypothesis. The alternate documented capacitor changes the conditional
20 kHz response by 2.374 mV. No fitted capacitor, actual A100K taper,
finite TL074 behavior, or physical equivalence is inferred.

CP738: passive 0.1 µF series/10 kΩ shunt reset pulse after an explicitly
forced post-diode voltage source. At 192 kHz, three hypothetical pulse
amplitudes, four finite ramp lengths and 4,096 frames per case,
actual ngspice agrees with independent exact first-order-hold
calculation in all 12 cases (worst 0.235 µV). Above-threshold sample
frame endpoints match the nominal CP736 positive reference
0.1188119 V; changing 10 kΩ to 100 kΩ introduces 3.484 V error.
This is an imposed pulse and mathematical threshold sample count,
not real comparator saturation, diode conduction, pulse timing or
CD4066 switch behavior.

CP739: the exact official [TI CD4066B datasheet](https://www.ti.com/lit/ds/symlink/cd4066b.pdf)
(SCHS051J) is a candidate manufacturer reference, not the verified
fitted CD4066N orderable. Numbered signal/control pins independently
match all four visible schematic roles (transfer C, reset A,
discharge B/D) and VDD14/VSS7. At the source's 0/+12 V supply,
the documented recommended analog path is 0–12 V, continuous
signal current magnitude at most 10 mA; actual control levels
and on-resistance at 12 V remain unqualified. The table provides
high control thresholds 3.5/7/11 V at 5/10/15 V and on-resistance
test values at 10 and 15 V, not a guaranteed interpolation at 12 V.
The source datasheet's recommended supply table 3–18 V and footnote
3–24 V disagree with one another and the absolute 20 V maximum;
the 12 V circuit falls within the narrower stated table.
No broadening of allowed supply, no fitted device or physical
switch behavior is inferred.

CP740: force capacitor-node voltages within 0–12 V and evaluate reset
(one switch), transfer (one switch plus smooth series resistance), and
anti-hang discharge (10 kΩ plus two series switches) separately.
Constant 125/180/240/400 Ω are independent hypothetical values from
the candidate's 10/15 V test table, not a 12 V switch model. Actual
ngspice verifies 120/120 static current budgets. Ninety-two conditions
are within the separate 10 mA continuous-current reference; 12 reset
and 16 unfiltered/hypothetical transfer cases exceed it (largest
forced current 96 mA), while all discharge cases remain within it.
This is a forced-node DC comparison, not the real capacitive
transient or a conclusion that the original hardware is unsafe;
the continuous rating does not determine allowed pulse current.
The actual 12 V on-resistance, switching waveform, part variation,
and measured hardware current remain unqualified.

CP741: actual isolated initialized-capacitor RC phases under fixed
hypothetical on-resistances of 125/400 Ω. Separate reset, anti-hang
discharge and two-capacitor transfer (three smooth-resistance values)
are tested with explicit initial voltages and 4,096 frames at 1 MHz.
The transfer reference is differential charge sharing through the
series switch and smooth resistance; reset/discharge use separate
RC decay. A clearly identified 1 TΩ diagnostic reference keeps the
otherwise isolated other capacitor observable. All 20 cases pass
(3.002 µV largest error); transfer charge-sum voltage is conserved
within 0.191 nV. This does not imply the original diode continues
or ceases charging during transfer, actual comparator/switch phase
timing, 12 V on-resistance, or physical fidelity.

CP742: original gate threshold B100K pot supplied through the visible
10 kΩ resistor. Actual ngspice checks all 54 combinations of nominal
12 V and separately forced 11.4/12.6 V, six electrical fractions,
and unloaded/1 MΩ/10 MΩ hypothetical comparator loading against
independent DC equations. Nominal open-loaded wiper spans 0 to
10.9091 V, not a presumed calibrated 0–10 V. The omitted rail-feed
resistor mutant changes the threshold at the upper endpoint by
1.091 V. Actual fitted taper, gate comparator high/low voltage,
and native board behavior remain unverified.

CP743: original 2.7 kΩ/2.2 kΩ gate divider with six imposed post-diode
source voltages and four hypothetical receiver loads. Actual ngspice
matches all 24 independent resistive-divider voltage/current references.
At a forced 12 V *after* the diode, the open-load output is 5.3878 V;
exactly 5 V would require 11.1364 V after the diode under that load.
An equal-resistor substitution gives a 0.612 V discrepancy. This
does not treat the raw comparator output as 12 V after the diode,
does not infer LED loading or diode drop, and does not establish
a hardware logic-high amplitude or exact 5 V gate.

CP744: exact previously pinned TI TL074 family model, with the
two explicit linear POLY translations only (original engine refusal
preserved), evaluated on the original visible AC input stage with
both documentary 100 pF and 470 pF feedback capacitor branches.
Nominal model ±15 V and circuit ±12 V extrapolation are separate,
eight non-grounded electrical fractions, two source resistances,
eight frequencies. At predeclared 0.1 dB / 2° comparison limits,
318/512 pass. The 194 refusals occur at 1 kHz (18) and
5/10/20/40 kHz (44 each), with both capacitor variants and rails
retained. The 21 prior ideal numerical and 32 grounded-wiper
endpoint refusals are not erased. The full receipt is linked
losslessly as gzip with exact compact summary and row count.
This is a candidate model comparison, not determination of the
installed capacitor, taper, actual noise, or physical envelope
follower behavior.

CP745: conditional initialized two-capacitor fixed conductance network
covers all eight forced combinations of transfer/reset/anti-hang
discharge, two hypothetical on resistances and two smooth end
configurations. Actual ngspice 32/32 agrees with independent
two-state eigenmode equations over 4,096 samples at 1 MHz from
10 V/1 V initial voltages, worst 7.472 µV. Explicit 1 TΩ
diagnostic references keep the off-state isolated capacitors observable;
the original source does not acquire these resistors. Forcing an
unseen concurrent discharge changes the trace by 4.750 V.
These masks are a test matrix, not physically reachable switch states:
comparator timing, rectifier charging current and actual CD4066
tolerances remain unresolved.

CP746: a separate translated TL074 single-section macro comparator
diagnostic with forced passive references and sense voltages around
the three documented input thresholds, nominal ±15 V model rails
and separately identified ±12 V extrapolation, plus three
hypothetical raw output loads. All 108 non-equal forced input
conditions give the predicted sign; 18 equal-input cases are
explicitly refused. The 12 V candidate raw high output spans
10.310–10.431 V in this exercise (before any diode), whereas
the 15 V candidate raw high spans 13.309–13.435 V. Do not infer
that the actual CD4066 at 12 V meets a high threshold, nor use
these raw candidate values as diode-delivered gate amplitude or
timing. Original POLY execution refusal, actual diode, control
pulse and hardware qualification remain false.
