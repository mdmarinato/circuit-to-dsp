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

## Checkpoint 629: manufacturing identity across revision filenames

[Diagnostic](../../scripts/check_super_vcas_manufacturing.py)
and [receipt](../../database/source-revision-audits/super-vcas-manufacturing-629.json)
confirm all 157 designators in the original rev2 BOM
and author-provided rev1-named placement CSV match:
27 root, 65 per two-VCA suffix, no missing or duplicates.
133 bottom and 24 top centroids are within the rev2
GKO rectangle (approximately x=10–68.42 mm,
y=10–111.6 mm). Twelve archive entries pass CRC,
with ten drill-tool diameters. Rename and duplicate controls
are refused. Matching reference identities and geometry
do not establish actual revision equivalence or pad-pin
and copper continuity; the discrepancy is retained.
