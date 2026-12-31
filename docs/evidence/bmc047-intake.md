# BMC047 Balanced Outs: exact original template

[Author module page](https://www.bartonmusicalcircuits.com/balanced/index.html)
and [original documentation](https://www.bartonmusicalcircuits.com/balanced/documentation.pdf)
are referenced by source metadata only. Redistribution rights
are unreviewed; no original PDF or board image is redistributed.

## Checkpoint 672

[Diagnostic](../../scripts/check_bmc047_intake.py) and
[receipt](../../database/source-revision-audits/bmc047-intake-672.json)
confirm the current original page/documentation exactly match
both archived SHA-256 identities. The 2019-08-31 document
draws one channel as a template for four. Actual HTTP graph
and convert refuse 422, raster schematic page 2 needs review.
The visible A100K input attenuator feeds a voltage follower
and unity inverting leg; each output branch retains two
back-to-back 10 µF capacitors, 10 kΩ ground reference and
1 kΩ output series resistance. No physical taper or omitted
numbered channel assignment is invented.

The original author explicitly warns of reversed MOTM supply
silkscreen labels. Preserve this as a source-revision blocker;
no actual connector mapping, board installation or power/phantom
tolerance is asserted. No native pin/net or complete/playable
DSP is qualified.

## Checkpoint 673: conditional differential and common-mode loading

[Diagnostic](../../scripts/check_bmc047_differential_boundary.py)
and [receipt](../../database/source-revision-audits/bmc047-differential-boundary-673.json)
retain both visible idealized series 10 µF capacitors in each
leg, each 10 kΩ ground reference and 1 kΩ series output resistor.
The driver pair is forced, and differential loads 600 Ω to
100 kΩ plus four explicit static side-shunt hypotheses are
tested. All 384 actual ngspice AC cases match independent
complex KCL (worst 9.56e-16 V/V). The ideal pair of equal
series capacitors is equivalent to 5 µF; substituting a
single 10 µF element is detected with 0.3116 V/V error.
With equal common-mode drive, equal 100 kΩ shunts and 2 kΩ
differential load, differential output is numerically zero.
Unequal 100 kΩ/10 kΩ shunts produce approximately 0.0583 V/V
differential output at 20 Hz under the same forced drivers.
These are conditional linear AC results, not claims of
polarized-capacitor leakage, ESR, bias or actual TL074,
physical connector mapping or phantom tolerance.

## Checkpoint 674: hypothetical coupling capacitor mismatch

[Diagnostic](../../scripts/check_bmc047_cap_mismatch.py)
and [receipt](../../database/source-revision-audits/bmc047-cap-mismatch-674.json)
preserve the nominal two 10 µF pairs and separately exercise
8/12 µF sensitivity alternatives, not measured component
values or a source-declared tolerance. All 128 actual
ngspice cases agree with independent complex KCL. For
equal common-mode drive at 20 Hz, 2 kΩ differential load
and equal static 100 kΩ shunts, matched nominal and
identically mismatched pairs have numerical differential
null. Unequal 4 µF/6 µF ideal equivalent leg capacitances
produce 0.0252 V/V differential output. Silently replacing
these unequal hypotheses with nominal matched capacitance
changes the response. The original nominal source remains
unchanged, and actual bias, ESR, leakage and physical
capacitance remain unqualified.

## Checkpoint 675: translated TL074 one-channel AC boundary

[Diagnostic](../../scripts/check_bmc047_tl074_boundary.py)
and [receipt](../../database/source-revision-audits/bmc047-tl074-boundary-675.json)
test the one visible channel template with pinned TI TL074
family models, original nominal input pot electrical positions,
±12/±15 V rail alternatives, two hypothetical source and
differential loads, three static side-shunt conditions and
the original capacitor pairs. 552/576 cases (2856/2880
observations) meet stipulated 0.1 dB/2° or absolute null
limits; all 192 fully grounded electrical-position cases
meet the null bound. The 24 refusals at 20 kHz remain explicit.
No fourth-channel native assignment, actual audio-taper
physical travel, actual fitted op-amp, capacitor bias or
connector/phantom tolerance is qualified.

## Checkpoint 676: matched ideal differential transient

[Diagnostic](../../scripts/check_bmc047_differential_transient.py)
and [receipt](../../database/source-revision-audits/bmc047-differential-transient-676.json)
apply a synthetic 0.1 V differential-driver pulse via PWL
at 48 kHz to both original nominal idealized series-capacitor
pairs. Four hypothetical loads, 19,200 samples each, are
compared to an independent exact first-order-hold
half-circuit recurrence. All four pass (largest error
1.68 nV vs 20 µV limit), with nearly zero common mode
under the forced symmetry. A single-capacitor substitute
is detected by approximately 25 mV transient difference.
The 100 kΩ load retains a finite approximately −0.136 mV
differential tail at the final sample: it is not turned
into an invented zero. Actual polarized electrolyte charge,
driver slew and complete circuit response remain unqualified.

## Checkpoint 677: generic ideal matched coupling DSP diagnostic

[Diagnostic](../../scripts/check_ideal_balanced_coupling_runtime.py)
and [receipt](../../database/source-revision-audits/ideal-balanced-coupling-runtime-677.json)
compile an original generic first-order-hold matched differential
output transfer to actual Vult JS and native C++ for four
fixed hypothetical differential loads, 48 kHz, no side shunts,
and explicit zero-state causal initialization. All four conditions
(153,600 scalar observations per host) agree with the independently
measured ideal passive transient boundary within 20 µV.
Worst native error 1.96 µV; worst JS error 5.02e-11 V.
Both outputs remain exactly antiphase within each host; exact
JS partition/repeat and native repeat are verified. This
standalone generic DSP diagnostic is not a complete balanced-output
module, user-facing plugin, actual op-amp or physical result.
The prior 20 kHz finite-model refusals and unqualified
electrolytic/phantom behavior are retained.

## Checkpoint 679: independent multitone holdout

[Diagnostic](../../scripts/check_ideal_balanced_coupling_holdout.py)
and [receipt](../../database/source-revision-audits/ideal-balanced-coupling-holdout-679.json)
exercise two fixed matched-load ideal conditions using an
independent 23/137/19013 Hz small synthetic voltage probe,
24,000 frames at 48 kHz, not a music recording. Actual
ngspice PWL knots, independent FOH calculation and compiled
Vult JS/native routes agree in both cases (96,000 scalars
per host, worst native-versus-SPICE 65.1 nV). This holdout
does not use the earlier pulse stimulus or change coefficients.
Actual repeat and partition checks pass. Source/device
physical equivalence and the real finite TL074 refusals
remain separate.
