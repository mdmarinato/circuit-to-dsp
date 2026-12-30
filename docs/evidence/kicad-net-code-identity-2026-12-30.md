# Explicit single-sheet KiCad net identities

KiCad XML records a net code as well as its name and numbered
contacts. The hierarchical inspector already requires canonical
unique codes. The generic single-sheet inspector and projector
formerly ignored codes entirely, accepting two differently named
nets with the same declared code.

In an authored RC XML control, use codes 1, 2 and 3 for GND, OUT
and IN. Change only OUT's code to 1. Previously the inspector
reported three apparently valid nets and the projector generated
the original RC graph despite the contradictory explicit identity.
The same mutation is exercised on the repository's native authored
rheostat XML export. This is malformed-input evidence, not an
assertion that KiCad normally emits duplicate codes.

Single-sheet inspection and direct projection now reject missing,
duplicate and noncanonical codes when any code is declared, before
the graph or typed model can be selected. Codes follow the existing
hierarchical profile's positive decimal syntax. Older uncoded XML
remains supported, and a valid coded graph is unchanged. The code
does not merge or split ambiguous nets by guessing.

The initial regression failed sixteen parser/inspection subcases
and two HTTP route/mount pairs. The corrected native upload is
refused rather than advertised as a verified topology.

    PYTHONPATH=tests:. python -m unittest test_kicad_net_codes -v
