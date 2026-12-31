# Len Popp legacy Noise / Sample & Hold original-source intake

The [pinned source project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Noise-SH)
declares **CC BY-SA 4.0** in its module README. This item-specific
license is distinct from other Len Popp modules. No original source
CAD, library or artwork is redistributed. The author explicitly
describes the PCB file as a placement guide for external Delptronics
Module Construction Set boards, not the complete fabricated board;
the actual external board layout remains unavailable.

Thirteen original assets are verified against exact Git blob SHA-1
and SHA-256. The legacy root declares PanelMisc and Main children.
The [literal intake script](../../scripts/check_len_noise_sh_intake.py)
counts 123 original component unit declarations, including 45 power
symbol blocks and 71 distinct non-power references (78 non-power
units). The original custom library contains 29 definitions and
none of its referenced symbol names are absent. Six symbol instances
refer to external, not author-pinned, power library definitions
(+12VA ×4, −12VA ×2). These declarations are not resolved net
connectivity.

KiCad 10.0.8 actual exact-source export exits 0 and declares all three
sheets, but emits zero components, nets and contacts. A separate
byte-identical local library alias under the conventional cache
filename yields the same empty result. Both observations are
refused; a zero exit code is not valid circuit extraction.
[Exact intake receipt](../../database/source-revision-audits/len-noise-sh-intake-533.json).
No synthetic netlist, white/pink noise, S&H, internal timer, board
or physical equivalence is certified.
