# Len Popp Switches — pinned source review

Author's [Switches](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Switches)
describes four soft-muted JFET channels with illuminated pushbuttons,
normalled inputs, a +5 V rail in addition to ±12 V and a negative-signal
cutoff observation. These are authored descriptions, not independently
verified circuit behavior. Source CC BY 4.0 per pinned README; no original
CAD/artwork redistributed.

## Checkpoint 372

Exact root, two reachable child schematics, PCB/project and README,
all six Git blob SHA-1 and SHA-256 identities verified. Native KiCad XML
export has three reachable files without diagnostic: 109 components,
72 nets, 326/326 unique declared contacts represented in literal
inventory. Strict hierarchy and board comparator both refuse
"Missing or duplicate declared unit pins." Eleven literal pinless
components, four anonymous non-plated mounting holes (H2/H4/H7/H9);
no anonymous plated pads observed. No broad exclusion, source
certification, DSP or physical claim. Original DRC and exact
switch/control model evidence remain required.

## Checkpoint 374

Actual original board DRC via KiCad 10.0.8, unchanged input files:
exit 5, 126 general violations (two courtyard errors, 124 warnings),
16 unconnected errors (four rail/ground and 12 LED/mute/switch nets),
102 schematic parity warnings. Preserve original ignored-check list
and exact reported nets; no repair, assumed connector continuity or
waiver. Original CAD board is split across boards and author describes
interconnections, but these measurements do not establish installed
bridge continuity or physical fidelity.
