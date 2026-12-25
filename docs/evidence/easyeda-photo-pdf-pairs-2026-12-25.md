# Tom Yum and Kra Pao: published photos, PDFs and board revisions

Source checkout for this intake check:
`6cd97aa0cf4dbf5fe4cf02fd5130bea7c86fa5d2` (tree
`eac56e9f2ef86589f687f9b666241529409cf6b9`).
The external source is
[musicdevghost/eurorack at 46ea69c](https://github.com/musicdevghost/eurorack/tree/46ea69ccd0693afc4483a81c83f1c7e80c044a32).
The root [MIT license](https://github.com/musicdevghost/eurorack/blob/46ea69ccd0693afc4483a81c83f1c7e80c044a32/LICENSE)
is pinned at the same commit. Kra Pao's README attributes the core design
to Thomas White and states permission for the author's use. No statement
about that permission is extended beyond the README. Nothing from these
source bundles is redistributed by this check.

| Design | Two genuine photos tested | Two schematic PDFs tested | EasyEDA PCB design silkscreen |
| --- | --- | --- | --- |
| [Tom Yum analog VCO](https://github.com/musicdevghost/eurorack/tree/46ea69ccd0693afc4483a81c83f1c7e80c044a32/TOM%20YUM%20-%20VCO) | `IMG_4874.png`: assembled front; `IMG_4876.png`: PCB surface with jack and component labels | `control_board.pdf`, `main_board.pdf`: both title blocks say `REV: 1.0` | Both boards contain literal `Rev. 1.1.3` on a silkscreen layer |
| [Kra Pao resonant low-pass gate](https://github.com/musicdevghost/eurorack/tree/46ea69ccd0693afc4483a81c83f1c7e80c044a32/KRA%20PAO%20-%20RESONANT%20LOW%20PASS%20GATE) | `IMG_4887.png`: socket and `CTRLBOTTOM` label; `IMG_4888.png`: exposed header and board stack | `control_board.pdf`, `main_board.pdf`: both title blocks say `REV: 1.0` | Both boards contain literal `Rev. 1.1.1` on a silkscreen layer |

These are paired by publication and module name. The tested photographs
do not expose a readable PCB revision marking. The schematic title-block
and PCB markings may follow different version schemes. Their literal
difference is not proof of an electrical difference, and the files do
not prove that the photographed build came from the supplied native CAD
and release files. Do not count either as an exact-revision photo-to-CAD
pair or use the photos to infer hidden nets.

Across both HTTP mounts, there were 14 review reports and two review
refusals, and all 48 direct graph, conversion or netlist requests returned
HTTP 422. The four PDFs produced 18–48 component candidates and 14–30
possible port/supply labels per page. These are OCR/geometry candidates, not
audited pins. The three reviewable photos produced 1–18 shape-only marks
and no ports. The narrow Kra Pao socket photo prompted a crop instead of a
report; retain this refusal rather than replacing the original with a
friendlier crop. The owned RC PDF converted on both mounts.

The fixture reader first expected every photo to produce a review report.
The replay explicitly pinned the socket photo's observed refusal to its
exact SHA-256 and exercised all fallback routes on it. No threshold or
implementation changed.

## Repeat the intake check

Use the upstream file paths above from the exact commit. Hash the raw
files before use. In the EasyEDA control and main archives, read the
`1-PCB_*.json` records and their top-level silkscreen `TEXT~` shapes.
Read the separately published PDF title blocks with a text extractor;
do not substitute a PDF rasterization for a camera photo. Use the
original PNG or PDF bytes in each POST:

- `/schematic-review?page=1` either returns review evidence carrying the
  source SHA-256 or refuses the narrow socket photo. Neither returns DSP.
- `/circuit-graph` with `X-PDF-Intake: 1`, `/convert` and `/netlist`
  should refuse these files rather than issue a graph, netlist or source.
- Repeat at `/circuit2vult/`; send
  [the owned vector RC](../../examples/vector_rc.pdf) to `/convert`
  as a positive control on each mount.

To advance either external case, obtain a same-board and same-revision
native netlist from the source tool, pin the control-to-main interconnect
and the component/model versions, then compare with an independent
electrical reference. Gerber archives and a partially visible connector
do not establish that evidence. This does not close Gate 7 or Gate 8.
