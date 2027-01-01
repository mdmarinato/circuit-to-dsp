# BMC021 Full Wave Dual Rectifier

- [Original author page](https://www.bartonmusicalcircuits.com/fwd/index.html).
- [Original dated PDF](https://www.bartonmusicalcircuits.com/fwd/documentation.pdf), November 5, 2016, page 4 schematic, page 5 BOM, page 6 PCB erratum.
- [Pinned intake receipt](../../database/source-revision-audits/bmc021-intake-839.json) and [replay](../../scripts/check_bmc021_intake.py).

The author describes two identical rectifier channels, with signal
AC coupling, manual/external bias, four TL074 amplifier sections per
channel, 1N4148 rectification and an optional 1N4733 limiter branch.
The first channel drawing includes numbered amplifier pins and
separate power drawing, but no complete numbered native graph or
board continuity proof. Author suggests optional channel 1 output to
channel 2 switching-jack normalization.

The final document page warns that the pictured PCB has reversed
positive/negative MOTM connector silkscreen labels. The actual board
revision, pad-to-rail continuity and assembly are not established by
this intake. Both the graph and conversion endpoints refuse the
image PDF (HTTP 422); schematic review is separate. No physical
fidelity, complete topology, or DSP export is qualified. Only source
links, hashes and factual scoped inventory are stored, not the author
PDF or artwork.
