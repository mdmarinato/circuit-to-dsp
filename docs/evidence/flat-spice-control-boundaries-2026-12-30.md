# Explicit character boundary for text netlists

The generic Python line splitter used to treat vertical tab,
form feed, file/group/record separators, NEL and Unicode line
and paragraph separators as record boundaries. A resistor and
capacitor separated by one of those invisible characters could
therefore import as two components, including through the real
HTTP projection routes. An authored raw ngspice reference using
vertical tab does not yield the ordinary newline-separated RC
response. It must not be silently repaired into another circuit.

Text, Markdown, direct graph and selectable PDF parsing now
normalize the documented LF/CRLF/CR line endings and reject
unsupported C0/C1 controls and Unicode line/paragraph separators
before block recognition. Tabs and the existing engineering
Ohm/micro labels remain supported. The error identifies the
code point and source line without emitting the raw invisible
character. The real local HTTP projection routes reject the
ambiguous input, and no unsupported topology is added.

    python -m unittest discover -s tests -p test_text_control_boundaries.py -v
    python -m unittest discover -s tests -p test_text_netlist.py -v
    python -m unittest discover -s tests -p test_text_block_boundary.py -v

Four focused tests and 24 text/block regressions passed; the
negative reproduction had 18 failed subtests before the fix.
No simulator or DSP gate changes.
