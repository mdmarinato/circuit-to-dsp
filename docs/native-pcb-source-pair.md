# Original schematic-to-PCB declared net comparison

An original source can be checked against an independent representation of the
same revision: the board designer's declared pad assignments. This is not
trace continuity, DRC, physical equivalence, or a numerical DSP result.

The pinned [Len Popp Buffered Multiple](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Buff-Mult)
provides both schematic and PCB. Its README identifies a two-channel 1:3
buffered multiple with input normalisation and dual LEDs. Original KiCad
bytes and git blobs were checked, exported with KiCad 10.0.8, and compared
by exact component reference, raw value and numbered pad/net assignments.

The [comparison receipt](../database/source-revision-audits/len-buff-mult-188.json)
reports 32 schematic components, 27 nets and 124 contact identities.
All 124 identities match PCB pads by declared net name, and all 31
electrical footprint values agree. A1 is an explicitly excluded power
cable symbol, with no electrical placed-unit pins; four board graphics
have no pads. These are reported separately, never silently counted as
electrical components. Each remaining declared active-unit pin occurs in
the exported XML and every XML contact has a declared unit pin.

Controls on temporary PCB copies changed only J6.T's assigned net from
OUT-2-1 to GND, and separately changed its footprint value. Both
differences were detected rather than reconciled. The limited comparator
handles numeric net-code/name KiCad board declarations; unsupported or
contradictory syntax refuses. Duplicate pad identities are reported and
conflicting net assignments refuse. It does not inspect actual copper
tracks or infer contact closure. No original board or schematic is
redistributed. Author's project README specifies CC BY 4.0.

The TL074 feedback circuits, two LEDs, power system, connector mating,
and actual output loading still require an independently qualified signal
model and physical reference. No DSP is promoted from this logical match.

```sh
python scripts/check_native_pcb_pair.py \
  --schematic /path/to/Buff-Mult.kicad_sch \
  --pcb /path/to/Buff-Mult.kicad_pcb \
  --schematic-sha256 4e309f8501609a8219da2a83215dc03c802bcfd03a97712a8ae7f278aebadd9a \
  --pcb-sha256 7f4515b0833e16c919faecb7ea4c5a621ea4d0d25f96b3eb93d854ca8432fc36
python -m unittest tests.test_native_pcb_pair
```

## Copper routing diagnostic, distinct from matching pad assignments

A KiCad 10.0.8 DRC was run on temporary snapshots of both original Len Popp
schematic/PCB/project-config trios (all files pinned and verified). The
[diagnostic receipt](../database/source-revision-audits/len-board-drc-189.json)
preserves counts, ignored check types and severity without copying artwork.
No original file was changed, no repair or fabrication action was taken.

| Original board | General issues | Unconnected items | Schematic parity issues |
| --- | ---: | ---: | ---: |
| Buffered Multiple | 66 warnings | 13 errors | 35 warnings |
| Passive Attenuator | 27 (3 errors, 24 warnings) | 0 | 5 warnings |

The 13 Buffered Multiple reported disconnected net labels exactly match the
declared net assignments of the two mating 13-pin connectors J9 and J10.
All 13 corresponding pin labels agree. This is consistent with separate
board sections, not independent proof of correct mating or continuity.
The issues remain recorded, never waived by the comparison.

The Passive Attenuator also matches all five values and twelve PCB pad
identities exactly. A temporary control deleted its sole track segment on
Net-(J1-PadT): the *declared* PCB pad assignments still matched all twelve
schematic contacts, but DRC now reported one unconnected item on that net.
This is an actual negative control proving that pad equality is insufficient
even for a simple passive device. Original DRC found no unconnected items,
but both original boards returned a nonzero violation status; no DRC or
physical certificate is inferred.

The local `scripts/check_native_board_drc.py` entry point requires a
three-file SHA-256 manifest, snapshots only those bytes, selects all
severities and schematic parity, and keeps the nonzero violation result.
