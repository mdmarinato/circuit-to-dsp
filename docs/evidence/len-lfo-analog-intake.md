# Len Popp Dual Analog LFO: source intake

The [author's module notes](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/LFO-Analog/README.md)
identify the original hand-controlled dual analog LFO with separate sine and
square outputs and two rate ranges. These are the author's documented
features, **not measured frequency or waveform results**.

Pinned revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`. The original native
root and reachable PanelPower child, same-revision PCB and project, README,
BOM and author schematic PDF were retrieved and checked against their exact
Git blob identities and SHA-256 digests. No CAD source or artwork was copied
into this repository. The original native root's declared hierarchy closes
with two files, 80 components, 51 nets, all 234 distinct declared electrical
contacts represented; A1 is literally excluded from the board and pinless.
These are declared contacts, not physical assembly or behavior.

The strict same-revision PCB check and the anonymous pad census both refused
the existing legacy board property syntax. The unchanged original KiCad DRC
returned exit 5: 126 general warnings, 17 unconnected errors and 0 reported
schematic parity items. Six checks were ignored by the original project; no
additional waiver or repair was applied. A zero parity count does not certify
the copper, especially with the strict native comparison still refused.

Evidence: [intake CP438](../../database/source-revision-audits/len-lfo-analog-intake-438.json),
[original DRC CP439](../../database/source-revision-audits/len-lfo-analog-drc-439.json).
The circuit remains source-reviewed and **blocked** for whole-device DSP.
Next: exact component/contact ledger, bounded review of the original board
syntax, manufacturer part mapping, and separate oscillator/shape/range
qualification. No inferred frequency, sine response, square duty, rail
interaction or physical equivalence is claimed.

## Subsequent literal review

CP441 verified all 80 components and 234 source contacts, including
17 matching mating-connector pairs, both original rate controls and timing
branches, two TL074 packages, four 2N3904 PBFREE, trim potentiometers and
four output jacks. Seven copied XML contact mutations refused.

CP442 attributed the original board syntax refusal to exactly 77 bare
`ki_fp_filters` metadata keys. An exact pinned **in-memory diagnostic copy**
quotes only those metadata keys; the original strict board still refuses.
The separate copy reaches the next distinct refusal: four unnumbered plated
pads on RV3/RV4. CP443 confirms 34 selected numbered pad labels against the
literal source and reviews primary manufacturer pages for Alpha family,
Central TO-92 NPN, Bourns trim and Kingbright LED; the anonymous slots are
geometrically consistent with two mounting brackets per pot. They have no
declared net, but their installed electrical role is not verified and the
refusal is retained. The exact packaged Central electrical model is not
obtained; the author switch datasheet link refused, no switch-state proof
is inferred. The source pot order suffix is incomplete and no knob curve
is invented.

CP444 isolated actual passive AC rate, square divider and comparator input
network: 300 complex observations across 20 cases with ideal independent
drivers, fixed resistance fractions, explicit loads, exact nominal passive
values. All pass; a wrong 220 Ω lower resistor and omitted 47 pF feedforward
capacitor detected. The comparator/integrator, timing range, BJT load/shaper,
startup, frequency, LED behavior and physical circuit remain unqualified.

Receipts:
[CP441 topology](../../database/source-revision-audits/len-lfo-analog-topology-441.json),
[CP442 board](../../database/source-revision-audits/len-lfo-analog-board-442.json),
[CP443 parts](../../database/source-revision-audits/len-lfo-analog-parts-443.json),
[CP444 isolated passive](../../database/source-revision-audits/len-lfo-analog-passive-444.json).

## Actual isolated comparator/integrator and conditional oscillator

CP446 exercised the original passive DC threshold/rate network with externally
forced feedback rails: all 240 observations across 60 cases passed independent
equations; an incorrect rail-bias resistor was detected.
CP447 exercised the isolated translated TL074 integrator with the literal
10 nF/470 nF capacitors, explicit initial condition and forced input:
eight slopes passed the predeclared 0.001 relative tolerance. The wrong
capacitor control was detected. CP448 exercised the isolated translated
comparator with externally driven ramps: twelve single transitions observed,
including nominal ±12 V and diagnostic ±15 V. Large summing excursions were
observed, not qualified as physical behavior.

CP449 closed the translated comparator/integrator core with the original
selected passive timing branches, **without the BJT/LED loading**. Eighteen
of 24 bounded scenarios showed periodic traces. All twelve explicitly
perturbed UIC runs and six natural 10 nF runs were periodic; six natural
470 nF runs did not reach periodic traces within the predeclared observation
bound. These failures remain results, not evidence of a broken physical
unit or a repaired oscillator. Actual assembled startup, waveform shaper,
sine/square outputs, complete device DSP and physical equivalence remain
unqualified.

[CP446 threshold](../../database/source-revision-audits/len-lfo-analog-threshold-446.json),
[CP447 integrator](../../database/source-revision-audits/len-lfo-analog-integrator-447.json),
[CP448 comparator](../../database/source-revision-audits/len-lfo-analog-comparator-448.json),
[CP449 core](../../database/source-revision-audits/len-lfo-analog-core-449.json).
