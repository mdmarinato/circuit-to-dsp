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
