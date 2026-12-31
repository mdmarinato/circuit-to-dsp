# Super Synthesis SCANNER revision 2: exact source intake

[Author's pinned module](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/SCANNER),
by Chris McDowell. The root and production module README at
the same revision explicitly declare CC0 and identify SCANNER
as the CV part of a four-way crossfader, not an audio VCA.

## Checkpoint 592

[Diagnostic](../../scripts/check_super_scanner_intake.py) and
[receipt](../../database/source-revision-audits/super-scanner-intake-592.json)
bind nine original assets by both SHA-256 and Git blob SHA-1:
root and production README, two-page author schematic PDF,
DipTrace schematic, main PCB and panel, assembly BOM, placement
CSV and main-board Gerber archive. Native authoritative
pin/net export remains unavailable. Actual local Circuit2DSP
HTTP intake and conversion refuse the .dch with 415; exact
two-page vector PDF has 1094/629 vector objects, both review
endpoints return needs_review, graph and convert refuse 422.
Both pages were visually inspected, not automatically
transcribed as complete connectivity. No model, DSP playback,
physical layout continuity or installed part is qualified.
