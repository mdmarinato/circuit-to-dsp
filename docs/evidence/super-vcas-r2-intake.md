# Super Synthesis VCAs revision 2: original intake

[Author's pinned module](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/VCAs),
by Chris McDowell. Both author README files specify CC0.
The module combines four VCAs and mixer routing; it is not
the separately reviewed Len Popp SSI2164 Quad VCA.

## Checkpoint 628

[Diagnostic](../../scripts/check_super_vcas_intake.py) and
[receipt](../../database/source-revision-audits/super-vcas-intake-628.json)
bind nine original assets by SHA-256 and Git blob identity.
The two author vector PDF pages were visually reviewed
(993/2135 vector objects); actual HTTP graph/convert refuse
422, both review endpoints return needs_review. Actual
native DCH graph/convert refuse 415. No authoritative
native pin/net export is available.

Preserve the author's exact manufacturing file names:
BOM and main Gerber refer to rev2, but the placement CSV
filename refers to rev1. This is not silently treated as
identical manufacturing revisions. No actual native pin
mapping, complete VCA law, installed board, playable DSP
or physical equivalence is qualified.
