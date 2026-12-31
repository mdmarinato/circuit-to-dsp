# CGS304 revision 3.0: exact manufacturer evidence intake

[Manufacturer drawing](https://www.elby-designs.com/webtek/cgs/cgs3xx/cgs304/cgs304-schematics.pdf),
[kit BOM](https://www.elby-designs.com/webtek/cgs/cgs3xx/cgs304/kc-2-cgs304.pdf),
and [PCB artwork](https://www.elby-designs.com/webtek/cgs/cgs3xx/cgs304/cgs304-pcb.jpg)
are referenced only. Manufacturer duplication/manufacturing rights
are retained; no drawing, board data or production artifact is
redistributed.

## Checkpoint 649

[Diagnostic](../../scripts/check_cgs304_intake.py) and
[receipt](../../database/source-revision-audits/cgs304-intake-649.json)
confirm that all three earlier catalog SHA-256 identities match
the manufacturer files actually obtained. Both mixed PDF pages
(210/176 vector objects and two image objects each) return
needs_review, graph/convert refuse 422. The manually inspected
signal page identifies two inverting stages, not a final
noninverting amplifier as previously written in the planned gate.
The overall polarity is noninverting, and the second feedback
pickup is after the 330 Ω series output resistor. The optional
first feedback capacitor's fitted state is unknown.

The drawing's supply capacitors are marked 50 V, while the kit
BOM lists 35 V. Neither is taken as the installed part rating.
The 820×411 JPEG is PCB artwork, not proof of a populated board.
No complete native pin/net export, playback or physical
equivalence is qualified. Analysis of generic standard stage
behaviors can proceed without reproducing the proprietary drawing.

## Checkpoint 650: isolated generic inverting summer

[Diagnostic](../../scripts/check_cgs304_summer_boundary.py)
and [receipt](../../database/source-revision-audits/cgs304-summer-boundary-650.json)
exercise a standard six-input inverting-summer educational
subcircuit matching the visible first-stage function, not a
manufacturer drawing, manufacturing artifact or full mixer
netlist. Both optional feedback capacitor assumptions,
two hypothetical source resistances, six individual basis
inputs and two signed superposition vectors are tested at
nine frequencies. All 288 actual ngspice observations agree
with independent finite-gain KCL (worst 3.68e-16). Omitting
one input is detected with almost unit error. Actual fitted
capacitor, source loading, TL072 behavior and complete mixer
remain unqualified.

## Checkpoint 651: generic remote-feedback load budget

[Diagnostic](../../scripts/check_cgs304_remote_feedback.py)
and [receipt](../../database/source-revision-audits/cgs304-remote-feedback-651.json)
exercise a separate standard inverting feedback stage with
load sensed after the series output resistance rather than
before it. Across five forced inputs and five hypothetical
loads all 25 actual ngspice DC cases agree with independent
finite-gain KCL. Only 23/25 have theoretical amplifier voltage
demand inside nominal ±12 V rails: a 100 Ω load with ±5 V
input needs approximately ±21.52 V and 50 mA. The mathematical
result is therefore not a valid rail-limited circuit behavior.
Moving the feedback pickup ahead of the output resistor is
detected. Actual current limiting, stability and TL072 model
are not qualified. This is a standard substage analysis,
not a reproduction of the entire manufacturer drawing.

## Checkpoint 652: isolated remote-feedback TL072 candidate

[Diagnostic](../../scripts/check_cgs304_remote_feedback_tl072.py)
and [receipt](../../database/source-revision-audits/cgs304-remote-feedback-tl072-652.json)
test the isolated generic remote-feedback stage with the
previously pinned translated TI TL072 family model, using
explicit ±12 V supplies and the same hypothetical loads.
21/25 DC cases meet 10 mV with earlier rail guards retained.
All four nonzero 100 Ω load cases refuse. AC 37/45 cases
meet 0.1 dB/2°; one refusal at 20 kHz, two at 40 kHz and
five at 60 kHz remain explicit. Moving the feedback pickup
ahead of the series resistor changes the response by about
0.333 V/V. This is a candidate semiconductor-family
boundary, not an actual fitted device, current-limit or
load stability certification, and not a full manufacturer
circuit or DSP export.

## Checkpoint 653: candidate summer optional-capacitor sensitivity

[Diagnostic](../../scripts/check_cgs304_summer_tl072.py)
and [receipt](../../database/source-revision-audits/cgs304-summer-tl072-653.json)
apply the same generic isolated standard summer conditions
to the pinned translated TI TL072 family model. 204/288
AC cases meet the stipulated 0.1 dB/2° or separate absolute
null limit; 36/36 cancellation cases meet the null limit.
The 84 refusals are 28 each at 20, 40 and 60 kHz and remain
explicit. The two optional-population alternatives differ
by 0.5003 V/V at 20 kHz for the same unit-input excitation;
the source cannot be treated as a single response until
the fitted optional part is established. No actual TL072
grade, populated circuit or complete DSP is qualified.
