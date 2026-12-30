# Explicit netlist extraction boundary

A local reproduction found that an explicit .netlist/.end wrapper
could discard a second active resistor written before the wrapper
or after its closing line, even through the real analyze entry.
An unclosed or nested wrapper could likewise be accepted by the
generic line parser. Markdown fenced and raw wrappers shared the
exterior-card ambiguity. Selectable PDF extraction additionally
projected the selected body's text before validating the complete
extracted document, allowing a second circuit card on another page
to disappear.

The parser now rejects exterior active records for plain wrapped
text/fenced decks, recognizes circuit-like exterior records in
Markdown and selectable PDF prose, and refuses nested/unclosed
wrappers. A harmless title/comment and normal surrounding document
prose remain supported in their respective formats. The PDF import
validates the full extracted text before assigning existing page
and line provenance. It does not infer unseen schematics.

The prior reproduction failed 19 assertions/subtests in the
text boundary regression; the selectable two-page PDF negative
control also failed before the PDF change. The new tests exercise
actual analysis, automatic conversion, all five local HTTP
entry routes at both mounts, document prose and page/line
provenance, and nested/unclosed delimiters. They require explicit
refusal rather than generating the smaller unintended circuit.

    python -m unittest discover -s tests -p test_text_block_boundary.py -v
    python -m unittest discover -s tests -p test_text_netlist.py -v
    python -m unittest discover -s tests -p test_pdf_intake.py -v
    python -m unittest discover -s tests -p test_http_intake_formats.py -v
    python -m unittest discover -s tests -p test_rc_ladder.py -v
    python -m unittest discover -s tests -p test_passive_network.py -v
    python -m unittest discover -s tests -p test_automatic.py -v

This is an input-recognition correction, not a new simulation
scope, new export profile, or physical fidelity claim.
