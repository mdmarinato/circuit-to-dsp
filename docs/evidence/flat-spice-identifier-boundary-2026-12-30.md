# ASCII identities and engineering value boundary

Lowercasing before validating connectivity silently merged some
Unicode node names into distinct ASCII names. The Kelvin symbol
(U+212A) lowercases to the ASCII letter k in Python.

An authored resistor network demonstrates the actual error:

```spice
Authored resistor divider
VIN in 0 AC 1
R1 in K 1k
R2 K out 1k
R3 k 0 1k
R4 out 0 1k
.end
```

At 1 kHz, fresh-process ngspice measured 1/3 at OUT, treating
the distinct node names as distinct. Replacing the Kelvin symbol
with the ASCII letter k gave 1/5, as did the ASCII uppercase K.
The original flat importer produced the merged 1/5 topology
for the first deck.

Arabic-Indic and fullwidth digits in an otherwise ordinary RC
resistance label were also previously accepted by the importer
and returned in the normalized netlist. The authored raw SPICE
decks using these tokens did not produce the required AC response,
while the ASCII token did.

The parser now validates original component, node and model
identifiers before lowercasing. Literal values allow ASCII digits
and the supported engineering unit glyphs (ohm and micro,
including their documented Unicode forms), not arbitrary lookalikes.
ASCII case-insensitive connectivity remains unchanged. The input
is refused with its original line; no additional connection or
component is invented.

The four focused tests exercise real ngspice and the actual
analysis and all five HTTP projection routes at both mounts.
The baseline failed 22 subcases, including all ten HTTP route/mount
combinations. This is software import and reference evidence,
not hardware equivalence.

    PYTHONPATH=tests:. python -m unittest test_text_identifier_boundaries -v
