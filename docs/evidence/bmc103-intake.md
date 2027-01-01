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
