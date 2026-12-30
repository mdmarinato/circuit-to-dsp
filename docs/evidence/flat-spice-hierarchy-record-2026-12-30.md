# Flat SPICE hierarchy record boundary

An unused subcircuit definition is not a top-level load. The generic
importer already refused whitespace-separated .subckt and .ends, but
attached punctuation could bypass both checks. The standalone Studio
also needed the explicit hierarchy guard before loading a flat graph.

The authored reference is a 1 kΩ / 10 nF RC with unity input, plus an
uninstantiated two-terminal subcircuit containing another 1 kΩ resistor
from OUT to 0. There is no X instance. Use fresh ngspice workers at 1 kHz
with each of the following boundary pairs:

| Opening | Closing |
| --- | --- |
| `.subckt unused in out` | `.ends unused` |
| `.subckt,unused in out` | `.ends,unused` |
| `.subckt"unused in out` | `.ends"unused` |
| `.subckt(unused in out)` | `.ends)` |
| `.subckt, unused in out` | `.ends, unused` |

All five measure 0.9980319045 V/V, agreeing with the unloaded RC
analytic transfer. The wrong flattened top-level graph measures
0.4997534424 V/V. All four decorated definitions were projected as
ordinary components previously, and each of the ten actual HTTP
projections accepted the comma form.

Match the hierarchy record even when punctuation is attached, report
the original opening or closing line, and refuse before projection.
Standalone editor and original Markdown intake use the same hierarchy
refusal; additional directives outside a chosen Markdown block are
not silently dropped. A comment remains a comment. The change does
not attempt to flatten hierarchical SPICE or replace separately
validated typed profiles.

Reproduce with `python -m unittest tests.test_spice_hierarchy_record`
and `make studio-import-check`. The baseline had 33 failed Python
subtests and one new Node control-flow failure. After the fix 43 focused
Python checks and all 18 Node control-flow checks passed. The actual browser
runner adds two hierarchy cases but no real browser run was possible
here. The reference establishes the software topology discrepancy,
not hardware or audio equivalence.
