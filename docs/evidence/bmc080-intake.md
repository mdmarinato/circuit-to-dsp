# BMC080 diode ladder low-pass filter: original source intake

The [author's registered project page](https://www.bartonmusicalcircuits.com/diodelpf/index.html)
links the six-page
[construction document](https://www.bartonmusicalcircuits.com/diodelpf/documentation.pdf).
The exact file identities are recorded in CP758; source bytes and
demonstration audio are not included in this repository.

Page 3 shows two seven-diode columns with four 0.1 µF cross-coupling
capacitors, a 2N3904 differential input pair and an additional
2N3904/2N3906 current-control pair. The differential output is a
TL071P section with two 10 µF coupling capacitors and nominal
10 kΩ / 470 kΩ resistor pairs. The output 1 kΩ series path and
6.8 kΩ + A50K resonance rheostat with 10 µF coupling are separate.
The cutoff summing resistors and both CV inputs are retained.

The author specifies ±12 V and expressly leaves ±15 V untested.
Do not silently qualify a ±15 V variant. The original page-3
schematic labels the two rail bypass capacitors **0.1 µF**. The
page-4 explanation and page-5 BOM instead specify **0.01 µF**
each. Both remain source evidence; the actual fitted values
are unknown. The four ladder capacitors are 0.1 µF in both;
the discrepancy involves only the two rail bypass components.
The switching diode BOM permits alternatives, and native
transistor/package/jack numbering is not available in this PDF.

Actual original PDF import: graph and convert both return HTTP
422, and page 3 schematic review returns HTTP 200 with
`needs_review`. This is a registered reviewed source case, not
a complete native graph, playable hardware clone, or physical
measurement. Next: measure the conditional bias, output and
current-control boundaries before attempting a bounded nonlinear
ladder model; retain all component and source ambiguities.

CP759: the visible B100K cutoff and 100K trim across the bipolar
rails, A100K CV1 pot to ground, direct CV2 input, 100 kΩ/47 kΩ
mixing resistors, 150 kΩ negative offset and 1 kΩ ground shunt
are retained. Six electrical fraction triples, five independent
CV pairs and three signed externally imposed PNP-base current
conditions give 90/90 actual ngspice DC comparisons against
independent loaded Thevenin equations, worst 3.56e-15 V. The
wrong 100 kΩ replacement for the 47 kΩ CCV branch differs by
0.365 V. This does not model actual PNP base current, transistor
collector behavior, real pot taper or ladder bias.

CP760: conditional small-signal AC readout with both 10 µF
coupling capacitors, 10 kΩ input resistors, two 470 kΩ
differential feedback/reference resistors and 1 kΩ output
series resistor. Four normalized source-drive patterns
(including common and differential mode), four independent
source impedance pairs, three receiver loads and eight
frequencies give 384/384 ngspice comparisons against an
independent finite ideal-gain equation, maximum 2.981e-8
V/V. Wrong 47 kΩ feedback changes the response by 83.72 V/V.
Normalized AC gain is not a large-signal voltage, and the
imposed 1e8 open-loop gain does not represent measured
TL071 bandwidth/saturation. The ladder and resonance return
are isolated at their explicit boundaries.

CP761: retain both the 100 kΩ + 10 µF input path and the separate
6.8 kΩ + A50K rheostat + 10 µF forced resonance path. Each
base receives its visible 10 kΩ pull-up and 1 kΩ link to the
**shared** 2.2 kΩ / 10 µF bias node. Three hypothetical base
load pairs, three electrical resonance fractions, four drives
and eight frequencies give 288/288 actual ngspice AC comparisons
against an independent three-node complex admittance matrix
(maximum 2.548e-14 V/V). Omitting the shared bias capacitor
changes the response by 0.06323 V/V. The forced resonance source
does not close the actual loop, and the hypothetical base
loads do not represent an identified or biased transistor.

CP762: both conflicting rail-bypass branches are measured separately
at the documented ±12 V with the visible 10 Ω and 10 µF parts,
three forced ripple patterns, three hypothetical load pairs and
eight frequencies. All 144 complex AC comparisons satisfy the
independent ideal RC reference (maximum 3.52e-16 V/V).
The 72 paired comparisons show a measurable maximum 0.004471 V/V
difference between the 0.1 µF schematic and 0.01 µF prose/BOM
branches. This does not choose the fitted capacitance or
qualify a ±15 V build. Physical capacitor ESR, supply impedance,
actual load and package coupling remain outside this bench.

CP763: complete visual population review of the original page-3
schematic against independently extracted page-5 BOM text.
The visible inventory contains 22 resistors, 14 directionally
oriented diodes, 13 capacitors, four pots, four BJTs and one
TL071. All seven diode branches in each column, all four
cross-capacitor taps, the pot ties, electrolytic polarities,
logical BJT E/B/C, all eight op-amp pins (three explicitly open:
1, 5, 8) and the ten numbered Eurorack contacts are recorded.
This covers 140 logical terminal incidences for the reviewed
Eurorack variant including those open pins. Separate BOM vs
schematic bypass values remain unresolved. Negative tests
detect omission, reversed diode, swapped PNP E/C, reversed
negative-rail bulk capacitor and an invented connection to
the open op-amp pin. Trim contact numbering, actual TO-92
numbered pin assignment, external jack numbering and remaining
MOTM contact numbering are unknown. This is source-bound visual
review, not proof of native PCB reference designators, netlist,
ground fill, continuity or complete DSP/hardware fidelity.

CP764: actual isolated small-signal ladder replay retains all
14 serial diode positions as explicitly imposed positive
incremental resistances and all four 0.1 µF cross-capacitors.
Five matched/asymmetric resistance pairs, four independent
collector drives, two hypothetical top loads and eight
frequencies yield 320/320 ngspice comparisons at eight internal
nodes. The independent eight-node complex matrix eliminates
the three top series devices analytically; maximum difference
is 1.325e-14 V/V. Omitting the fourth cross capacitor changes
the result by 0.322 V/V. Full receipt is retained losslessly in
a deterministic gzip and linked by both compressed and original
SHA-256 in the compact JSON. The imposed resistances are not
computed from a fitted diode's actual bias, so this does not
qualify a nonlinear ladder, cutoff calibration, transistor
behavior, closed resonance loop or full physical module.

CP765: TI's own [TL071 product page](https://www.ti.com/product/TL071)
links the [SLOJ066 model archive](https://www.ti.com/lit/zip/SLOJ066)
and [TL07xx datasheet](https://www.ti.com/lit/ds/symlink/tl071.pdf).
The exact single archived TL071.301 member and both source hashes
are pinned. Its nominal model rails are ±15 V; this does not qualify
the original module's ±12 V or authorize the author's untested
±15 V variant. The datasheet page-3 P-package numbered input,
output, supply and open pins correspond to the visible drawing
(TI's present P-package table lists 1, 5 and 8 as NC).
The unmodified model's actual ngspice nominal-supply probe
produces no output vector: the POLY code model is unavailable,
even though the API calls return zero. This refusal is retained.
No TL074, TL071H or fitted-package substitution is made. The
vendor model/datasheet bytes are not redistributed.

CP766: separate translated TL071 readout, changing only the two
exact linear POLY statements and using explicit DC rail source
syntax. An initial authored harness used a bare Vrail name which
the workbench wrapper treated as a rheostat; those invalid
attempts are not attributed to the manufacturer model. Explicit
DC source tokens and unique rail/input nodes fix the harness
without changing source topology or coefficients, and a
regression checks that the wrapper retains both voltage sources.
All 96 valid decks completed their eight frequency observations,
giving 372/768 passes and 396 numerical refusals under the
existing 0.1 dB, 2° and 0.001 V/V null guards. Each rail variant
contributes exactly 186 passes and 198 refusals; all 288 cases at
10/20/40 kHz refuse, and 12/96 ideal null conditions pass
(maximum null residual 0.001290 V/V). The 15 V macro nominal
rail and 12 V extrapolation diagnostic are separate from the
author's original circuit qualification. The full lossless
receipt is linked by compressed and original hashes. Native
POLY refusal, actual differential ladder loading, active
resonance, and physical fidelity remain unqualified.

CP767: the exact [onsemi family datasheet](https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf)
is reacquired with the previously pinned hash. The 25 °C
family-typical forward graph (1–100 µA only) is independently
read again using the pinned existing graph extraction.
Both seven-diode columns retain every series position and
the four original DC-open cross-capacitors. Collector currents
are externally imposed, not generated by the BJT current
sink. Out of 100 independent current pairs, 36 are inside the
forward graph domain and match all 14 voltages plus both current
observations; 64 pairs containing nonforward, below-domain or
above-domain current are expressly refused with no fabricated
output. Worst voltage difference is 1.244e-14 V and bypassing
one diode changes the corresponding final node by 0.455 V.
This conditional graph is not a measured fitted diode,
current-control transfer, reverse leakage, reverse recovery,
or real nonlinear ladder waveform.

CP769: exact onsemi manufacturer candidate documents for
[2N3904](https://www.onsemi.com/pdf/datasheet/2n3904-d.pdf)
and [2N3906](https://www.onsemi.com/pdf/datasheet/2n3906-d.pdf)
are pinned and reviewed visually and by text. Both specified
TO-92 candidate package drawings identify pin 1 emitter,
2 base and 3 collector. All four source logical transistor
contacts can be listed against this candidate map, not the
unknown native footprint or actual manufacturer's pinout.
Both page-2 gain tables specify 0.1 mA as the lowest listed
collector-current test at |VCE|=1 V, 25 °C, and do not supply
an upper gain limit there. Minimum gain is 40 (NPN) and 60
(PNP) at that condition; no gain below 100 µA or at another
collector voltage is invented. The NPN PDF's text extraction
emits a bounding-box warning, retained in the receipt; the
pin marking drawing and numeric evidence were reviewed.
Actual fitted part, current sink behavior, PCB continuity
and hardware remain unqualified.

CP770: isolate the visible 10 kΩ feed to the sink-base node
and the 1 kΩ link between the common differential emitters
and sink collector. Three imposed base voltages, three
collector voltages and eight imposed voltage differences
produce 72/72 DC current comparisons; replacing the 1 kΩ
resistor with 10 kΩ changes the conditional link current by
90 µA. The sum of two forward currents within the existing
1–100 µA typical diode graph must lie in 2–200 µA. **Only if**
the externally imposed tail current equaled that sum, 36
cases meet this necessary bound and 36 cannot. Meeting it
does not establish either individual column current;
actual transistor base currents and the relation between
tail and collector-current sum remain unqualified.
