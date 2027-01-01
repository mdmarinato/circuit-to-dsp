# BMC103 Clipper Bank: original source boundary

The original [project page](https://www.bartonmusicalcircuits.com/4hpclip/index.html)
and [March 20, 2023 documentation](https://www.bartonmusicalcircuits.com/4hpclip/documentation.pdf)
were retrieved from the registered Barton source and verified against their exact hashes.
The page 2 visual schematic contains four DC-coupled channels with cascaded input jack
normalization. The first two use antiparallel 1N4148 and red LED ground clamps and
noninverting makeup stages. The next two use antiparallel diodes in the feedback of
inverting stages, followed by inverting makeup stages. Each output has a 1 kΩ series
resistor.

The page 2 soft LED makeup feedback is visibly 330 kΩ, but the page 3 parts list
contains no 330 kΩ resistor and lists one 270 kΩ (shown in the hard LED makeup stage).
The installed soft LED feedback value is unknown. Red LEDs lack an orderable part
number, and the document is not a native numbered-contact netlist. The physical
PJ-323M jack-to-footprint mapping and board continuity are not verified. No nonlinear
device curve, rail behavior, or physical comparison is inferred. The source has
mixed/raster schematic content: the actual converter rejects graph and conversion,
while the review route returns needs_review. The author source itself is not distributed.

Replay: `python scripts/check_bmc103_intake.py --directory /path/to/exact/source`.
The receipt is a scoped documentary review, not a complete circuit model.

## Conditional normal-chain loading

Under explicitly forced-open diode and ideal virtual-ground assumptions, actual
ngspice DC agrees with independently calculated grouped source loading for all
16 input patch masks at 1 kΩ and 10 kΩ hypothetical source resistance (32 cases).
The first unpatched input is forced to ground; subsequent unpatched inputs
use the preceding input rather than always input 1. Four distinct low-signal
test voltages, all eight internal input/clip observations and the original
100 kΩ feeds, hard clamp shunts and soft feedback ratios are retained. The
always-first mutation differs by over 10 mV. This exercise is not a nonlinear
clipping model, actual jack-contact mapping or whole-circuit qualification.
Replay: `python scripts/check_bmc103_normal_chain.py`.

## Forced conditional silicon load lines

The exact onsemi 1N914/1N4148 family datasheet was retrieved anew, with the same
SHA-256 and 25 °C typical 1–100 µA graph readings as the existing Mixer2
detector evidence. It is an explicitly conditional family reference, because
the BMC103 author specifies a generic 1N4148, not a verified manufacturer
orderable. For each of nine typical graph points, both polarities and
10 kΩ/100 kΩ hypothetical output loads, an independent KCL reference
predicts the input needed to impose the graph voltage. An actual ngspice
forced-voltage diagnostic checks clip voltage, loaded nominal makeup output,
and required clamp current for hard and soft silicon cells (72/72).
The 1.2 MΩ hard shunt and 22 kΩ soft feedback mutation controls both fail.
The graph interval represents reading uncertainty, not part variation.
No diode curve is fitted or extrapolated; reverse leakage/capacitance,
finite amplifier behavior, red LED parts and actual board behavior remain
unqualified. Replay: `python scripts/check_bmc103_silicon_loadline.py --diode /path/to/exact/1n914-d.pdf`.

## Candidate numbered jack documentation

The author's BOM page 3 PDF annotation directly links the Tayda PJ-323M orderable.
The original product path and current [vendor product listing](https://www.taydaelectronics.com/pj-323m-3-5-mm-mono-phone-jack.html)
identify PJ-323M (A-2557). The current listing links the exact
[vendor one-page drawing](https://www.taydaelectronics.com/datasheets/files/A-2557.pdf).
Page 1 visually identifies terminal 3 as sleeve, 4 as tip and 5 as the normally
closed tip contact, with the closed pair 4/5. The top-view drawing shows 3/4/5
in order from front to back, 5.3 mm then 5.8 mm pitch. This is useful candidate
component documentation, not a numbered author PCB mapping: the author's
schematic has no visible contact numbers on its jack symbols. Native footprint
mapping, installed part and measured continuity remain unresolved.
Replay: `python scripts/check_bmc103_jack_document.py --directory /path/to/exact/source`.

CP706: input-driven, closed-domain monotone interpolation of the same
pinned family-typical silicon graph. Under the conditional ideal circuit,
zero external source resistance, inactive opposite diode and 25 °C graph,
absolute input domains are approximately 0.39585–10.54390 V (hard)
and 1.34131–12.28209 V (soft). An independent piecewise resistor/offset
ngspice circuit drives the input voltage, rather than forcing clip voltage;
the soft branch uses an explicit hypothetical high-gain amplifier.
96/96 interpolated cases pass both 0.1 µV voltage and 1 pA current
comparison guards and selected current segment bounds, while 24 below-
domain and 20 above-domain inputs are explicitly refused without output.
At +5 V and hypothetical 100 kΩ load, nominal interpolated outputs
are +5.936877 V and +5.251634 V; negative values reverse only in the
matched ideal hypothesis. A 1 V input is supported hard but not soft.
Four wrong-resistor/wrong-graph-sign controls fail. Any centered waveform
traverses unsupported near-zero input, so this does not qualify playback,
LEDs, full nonlinear diode behavior, actual rails or complete hardware.
