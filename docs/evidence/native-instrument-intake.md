# Native instrument intake: RC.3 versus local candidate

The published `v0.10.0-rc.3` tree and this local change were compared on
the same XML bytes through both HTTP mounts. We kept native intake,
declared contacts, DSP export and numerical reference tests separate.

| Original circuit or control | Export | Sheets / components / nets / contacts | RC.3 intake | Local intake |
| --- | --- | --- | --- | --- |
| [Eddy Bergman VCO Maximus](https://github.com/eddybergman-rgb/VCO-MAXIMUS/tree/5c6b168b16b86b67bf1f9d189a9a20048e8ccf2e) | Fresh KiCad 10.0.8 from pinned files | 4 / 114 / 89 / 366 | Refused | Inspection, 21 cross-sheet nets |
| [BleepSound CD40106 VCO](https://github.com/BleepSound/cd40106_vco/tree/6f40484e0270650dfd7ca1640d91a308abf33657) | Fresh KiCad 10.0.8, same bytes as the PDF review comparison | 4 / 127 / 93 / 375 | Refused | Inspection, 9 cross-sheet nets |
| [Bent Wavefield Atari Punk Console](https://github.com/wenbakefield/bent-wavefield/tree/d500381fbee2cdaac9698c79c65a488d2021faf1/apc_synth) | Original published XML | 1 / 8 / 9 / 28 | Inspection | Inspection, physical timer model required |
| Same Atari Punk Console revision | Fresh KiCad 10.0.8 export of the unchanged schematic | 1 / 13 / 14 / 41 | Inspection | Inspection, physical timer model required |
| KiCad repeated-sheet control | Fresh KiCad 10.0.8 | 3 / 68 / 52 / 164 | Refused | Inspection, 4 cross-sheet nets |

The four Maximus schematics were exported from `VCO_Maximus/VCO_Maximus.kicad_sch`
at the pinned revision. The two Atari Punk Console exports were tested
separately, not combined or treated as independent synth designs. Neither
was made to fit the ideal two-timer profile: the required real LM555 model
is still missing. No source file was altered or added to the repository.

Each of these five XML inputs was sent to both `/circuit-graph` and
`/convert` on the root and `/circuit2vult` mounts on each revision:
40 requests total. No request contained an export payload in its
response, and all 20 direct conversions returned 422. The returned
counts were compared with the independently enumerated XML rows. This
cross-check is not a second CAD engine or a validation of wiring on a board.

The installer-free Node harness runs Studio's actual import state code
with a simulated HTTP response on both mounts. It checks that a matching
hierarchy reports inspection and never loads a model, and that replies
with a mismatched digest or an unexpected netlist are refused. The Python
tests cover malformed contacts, ambiguous hierarchy, and refusals for
model-selection headers. No interactive browser was exercised for this
change.

The [owned compressor control](../factory-compressor.md) was also checked
numerically, with separately compiled C and ngspice at 44.1, 48 and 96 kHz.
The worst output error was **4.68 µV**; the worst burst gain error was
**0.00000312 dB**. Doubling release produced 160 ms rather than 80 ms. No
media was written. This is not a Dyna Comp or an optical compressor model.

**Qualification:** improved real native intake, not an independently
qualified external synth/compressor conversion. Keep [Gate 8](../factory-mvp.md)
open. For a first external positive, require the exact component model,
input/output and load, plus an independent startup/frequency or
gain/attack/release reference. Do not claim success for either the famous
name or the graph alone.
