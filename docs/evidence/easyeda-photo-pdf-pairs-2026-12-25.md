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

## Native PCB header evidence, not a netlist

The [EasyEDA Std PCB format](https://docs.easyeda.com/en/DocumentFormat/3-EasyEDA-PCB-File-Format/)
gives the pad's net, pad number and layout coordinates as explicit fields.
The [offline checker](../../scripts/check_easyeda_stack_headers.py)
reads the already-pinned PCB JSON members without opening EasyEDA's cloud
editor or joining nets. It selects two specified 1×10 through-hole headers
per board, requires ten unique numbered pads, and records exact pad net
labels. It compares corresponding numbers using explicit aliases (including
`AGND` to `GND`), not an automatically chosen rotation or polarity.
These are design metadata names, not proof that analog grounds are joined
in a built module.

| Design | Control → main | Matched same-number pads | Reverse-order mismatches (nets / coordinates) |
| --- | --- | --- | --- |
| Tom Yum | J2 → H1, upper | 10/10 | 4/10 · 10/10 |
| Tom Yum | J3 → H2, lower | 10/10 | 8/10 · 10/10 |
| Kra Pao | J1 → J1, upper | 10/10 | 8/10 · 10/10 |
| Kra Pao | J2 → J2, lower | 10/10 | 8/10 · 10/10 |

The worst same-number coordinate delta was 0.001 native layout units
(Kra Pao lower); the declared comparison limit is 0.002. This is
comparison in the published files' apparent shared drawing frame, not a
mechanical tolerance or a validated physical mating direction. Reversing
the numbers disagrees on **both** supply pads for all four pairs. Tom Yum
has +12 V declared at pin 1 of the upper pair but at pin 10 of the lower
pair; a blanket pin-1 power assumption is invalid even for one module.
In Kra Pao the footprint fields specify male on control and female on
main, but both carry the same supplier-part field `C57369`. Do not
treat that field as proof of the actual mating parts.

To reproduce, extract the one `1-PCB_*.json` member from each pinned
control/main archive. The Tom Yum downloads contain one nested ZIP layer.
Supply the JSON files in control-then-main order:

```sh
python -m scripts.check_easyeda_stack_headers tom-yum control-pcb.json main-pcb.json
# Repeat with the Kra Pao files and profile "kra-pao".
```

Next obtain a trusted schematic netlist from the source tool (see
[EasyEDA export options](https://docs.easyeda.com/en/Schematic/Export-NetList/)),
verify all schematic pins against these pad records, and independently
confirm the physical assembly and signal/reference-load conditions. No
copper or physical continuity, netlist import, simulator output, or DSP
export was established by this check.

## Native schematic flags versus the declared PCB pads

The [schematic header checker](../../scripts/check_easyeda_schematic_headers.py)
uses the four exact `1-Schematic_*.json` archive members and the matching
four PCB members. It uses the documented
[EasyEDA Std schematic records](https://docs.easyeda.com/en/DocumentFormat/2-EasyEDA-Schematic-File-Format/index.html):
the numbered `P` pin anchor inside the selected `LIB` symbol, consecutive
`W` wire vertices, literal `J` junctions, and the anchored `F` port/ground
flag. A wire crossing without a junction does not create a connection.
The check stops at local named paths; it does not merge disconnected
components by matching text or infer links between sheets or boards.
The only spelling aliases in this comparison are `+12v` → `+12V` and
`-12v` → `-12V`.

| Design | Schematic flag matches its corresponding PCB pad | Flags lost when interior junctions are ignored |
| --- | --- | --- |
| Tom Yum | 40/40 | 12 (6 control, 6 main) |
| Kra Pao | 40/40 | 16 (8 control, 8 main) |

Pins on the ground branches show why comparing labels by proximity or
following only wire endpoints would be incomplete. The unjoined control
leaves those flags unresolved, not reassigned. A separate synthetic
crossing control distinguishes an unmarked crossing from a conflicting
join. No coordinate tolerances or photos are used in this comparison.

```sh
python -m scripts.check_easyeda_schematic_headers tom-yum \
  control-sch.json main-sch.json control-pcb.json main-pcb.json
```

Repeat with `kra-pao` and its own archive members. An audited header is not
a complete netlist. KiCad 10.0.8's direct `sch export netlist` command
refused the untouched EasyEDA project JSON; the supported GUI import route
was not evaluated. This is neither an official EasyEDA netlist export
nor proof of physical assembly, PCB copper routing, models, simulation
or DSP export.
