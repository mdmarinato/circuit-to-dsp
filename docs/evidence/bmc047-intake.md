# BMC047 Balanced Outs: exact original template

[Author module page](https://www.bartonmusicalcircuits.com/balanced/index.html)
and [original documentation](https://www.bartonmusicalcircuits.com/balanced/documentation.pdf)
are referenced by source metadata only. Redistribution rights
are unreviewed; no original PDF or board image is redistributed.

## Checkpoint 672

[Diagnostic](../../scripts/check_bmc047_intake.py) and
[receipt](../../database/source-revision-audits/bmc047-intake-672.json)
confirm the current original page/documentation exactly match
both archived SHA-256 identities. The 2019-08-31 document
draws one channel as a template for four. Actual HTTP graph
and convert refuse 422, raster schematic page 2 needs review.
The visible A100K input attenuator feeds a voltage follower
and unity inverting leg; each output branch retains two
back-to-back 10 µF capacitors, 10 kΩ ground reference and
1 kΩ output series resistance. No physical taper or omitted
numbered channel assignment is invented.

The original author explicitly warns of reversed MOTM supply
silkscreen labels. Preserve this as a source-revision blocker;
no actual connector mapping, board installation or power/phantom
tolerance is asserted. No native pin/net or complete/playable
DSP is qualified.
