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
