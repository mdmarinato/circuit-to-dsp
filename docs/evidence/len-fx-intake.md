# Len Popp digital effects (Accu-Bell ABE-01) source intake

## Pinned original source (checkpoint 549)

The [original FX module](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/FX)
is pinned to the existing catalog's Len Popp source revision.
The item README licenses the module design CC BY 4.0, specifies
KiCad 6.0.8, and identifies the external **Accu-Bell Effector
ABE-01**, not an inferred DSP chip or algorithm. It describes
chorus and reverb as stereo and echo as mono delivered on both
outputs. The original author also notes a mechanical right-angle
socket fit problem and an alternative vertical arrangement.
Seven unmodified original assets are verified by Git blob SHA-1
and SHA-256; no original CAD, artwork, or external algorithms
are redistributed.

The [intake diagnostic](../../scripts/check_len_fx_intake.py)
and [receipt](../../database/source-revision-audits/len-fx-intake-549.json)
export the original reachable two-sheet schematic with KiCad 10.0.8:
66 components, 42 nets, 206 numbered contacts, all 206 unit-declared
contacts represented. Six pinless inventory items are explicitly
recorded; A2/H1/H3/H5 are board-excluded. Strict native schematic
and board comparison both refuse missing or duplicate declared
unit pins. The board has two anonymous NPTH and eight anonymous
plated pads, not assumed electrical contacts.

A1 has thirteen exactly declared terminals: one input, five
controls, VPOT, two differential output pairs, +8 V and ground.
The original reviewed assets contain no internal ABE-01 DSP
implementation. No chorus/echo/reverb algorithm is invented;
the whole circuit is registered **blocked**, pending independent
board/connectors, original module documentation/internal implementation
or actual physical reference, analog path and digital fidelity evidence.
