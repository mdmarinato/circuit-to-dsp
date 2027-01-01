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
