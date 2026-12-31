# Super Synthesis SVFs revision 3: exact source intake

[Author's pinned module](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/SVFs),
by Chris McDowell. Both README files declare CC0 for the author
project and identify two DC-coupled state-variable filters.

## Checkpoint 603

[Diagnostic](../../scripts/check_super_svfs_intake.py) and
[receipt](../../database/source-revision-audits/super-svfs-intake-603.json)
bind nine exact original assets by SHA-256 and Git blob identity.
The four-page author vector PDF was visually inspected; native
authoritative DipTrace pin/net export remains unavailable.
Actual local HTTP graph/convert refuse the exact .dch with 415,
and PDF graph/convert refuse 422. All four PDF review endpoints
return needs_review; vector object counts 1366/978/481/481.
No automatic source-graph, filter model, playable DSP,
physical chip installation or electrical equivalence is certified.

## Checkpoint 604: original manufacturing identities and outline

[Diagnostic](../../scripts/check_super_svfs_manufacturing.py)
and [receipt](../../database/source-revision-audits/super-svfs-manufacturing-604.json)
compare all 111 original BOM and placement designators, no
missing or duplicate identities, 91 bottom and 20 top.
All centroids are inside the original named GKO outline
(x≈0.5–60 mm, y=0–101.6 mm). Twelve Gerber archive entries
pass CRC, with seven through-drill tool diameters. Renamed
and duplicated placement controls are refused. The generalized
archive checker reproduces the entire historical SCANNER
CP593 receipt byte-for-byte. This is manufacturing identity and
bounding geometry, not pad-pin or actual copper continuity.
