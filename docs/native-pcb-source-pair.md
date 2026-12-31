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
