# BMC082 Quad Triangle Frequency Doubler: original source boundary

Original [author project](https://www.bartonmusicalcircuits.com/4hp/freqdoubler/index.html)
and [documentation](https://www.bartonmusicalcircuits.com/4hp/freqdoubler/documentation.pdf)
have pinned identities in the [intake receipt](../../database/source-revision-audits/bmc082-intake-970.json)
and [replay](../../scripts/check_bmc082_intake.py). The
four-page document includes the full four-channel
schematic on page 3 and parts/board drawings on
pages 3–4. Graph and conversion refuse the image PDF
with HTTP 422; schematic review is not a complete
electrical graph.

The author describes four cascaded full-wave rectifiers
with three switching-jack normals, allowing separate
inputs or successive stages. Each input and output
has a 10 µF drawn coupling capacitor. The rail bypass
capacitors are 0.01 µF in drawing/prose and 0.1 µF
in the BOM. The diode BOM allows 1N4148 or another
switching diode; exact fitted parts are unknown. The
author describes PJ-323M jacks and explicitly states
that the traced board image omits ground connections.
No physical jack pin, package identity, diode dynamics,
installed capacitance or whole-circuit DSP is qualified.
