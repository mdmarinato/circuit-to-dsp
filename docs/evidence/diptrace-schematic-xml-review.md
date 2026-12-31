# DipTrace schematic XML: read-only structural review

The [vendor schematic XML format documentation](https://www.diptrace.com/support/tutorials/xml_specs_Schematic_html/)
describes an explicit source document and both part-pin and net
membership lists. The read-only diagnostic
[`inspect_diptrace_schematic_xml.py`](../../scripts/inspect_diptrace_schematic_xml.py)
checks bounded XML, dense part/net IDs, valid sheet references,
and equality of the two membership representations. It keeps
explicit not-connected markings distinct from an absent net
without that marking. It refuses partial exchange flags,
deleted objects, duplicate/dangling memberships, contradictory
NC status, malformed IDs and entity/DTD inputs.

The part-level pin index is not a physical terminal number.
No library pin/footprint mapping, hierarchy expansion, copper
continuity, DCH origin, complete source, or physical qualification
is inferred. Three authored synthetic tests cover the structural
contract and nine mutations plus an entity refusal. There has
been no authentic author XML export in this environment.

## Native source next step

From a suitable licensed/evaluation DipTrace installation,
open a pristine local copy of the pinned original DCH and
use a separate native schematic XML save. Keep the original
unchanged; retain version, original/export hashes and any
dialogues affecting export. Verify complete export rather than
selected plug-in data. Compare all BOM/placement designators,
embedded library pin definitions and actual net memberships to
the separately audited PDF and manufacturing data. For SCANNER,
preserve the five unshown J2 terminal numbers, physical
channel suffixes and R24/J4 normal-vs-tip until verified.
A separate PCB XML, when available, can test schematic/board
mapping but not copper continuity or mounted hardware.

The cloud Debian environment presently has neither DipTrace
nor Wine. [Vendor downloads](https://diptrace.com/download/download-diptrace/)
document the Windows trial and Linux compatibility through
Wine. No trial or license was accepted. Actual DCH remained
refused by Circuit2DSP; this diagnostic does not enable raw
DCH conversion or playback.
