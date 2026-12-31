# BMC062 Simple Blend: original source intake

[Author module page](https://www.bartonmusicalcircuits.com/blend/index.html)
and [original documentation](https://www.bartonmusicalcircuits.com/blend/documentation.pdf)
are referenced by exact metadata. Redistribution rights are not
established; no author PDF or PCB image is redistributed.

## Checkpoint 655

[Diagnostic](../../scripts/check_bmc062_intake.py) and
[receipt](../../database/source-revision-audits/bmc062-intake-655.json)
confirm the current author page/PDF match both archived SHA-256s.
The five-page PDF graph/convert refuse 422, and the raster
schematic page 2 needs review. Both visible channels use
grounded-wiper blend loading and two inverting amplifier
stages. The author documents 220 kΩ second-stage feedback
and a first-run 100 kΩ PCB silkscreen error; the fitted
part in any actual board is unknown. Supply bypass data
differ: schematic/text 0.01 µF vs parts list 0.1 µF.
The original prose divider estimates need to be checked with
the visible summing resistors as loads, not accepted as
physical transfer evidence. No native pin/net or complete
DSP is certified.
