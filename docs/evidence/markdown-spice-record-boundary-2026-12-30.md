# Markdown SPICE record boundary

A selected fenced netlist must not silently discard additional circuit
records outside the fence. The generic outside-record predicate
previously missed attached .opt/.inc/.lib tokens and model-card
punctuation. A valid RC or diode body could therefore be converted
with its adjacent circuit directive omitted. The parser never opened
an external file in these rejected or previously accepted Markdown
cases; losing the declared dependency was the defect.

The existing [implicit capacitance](flat-spice-capacitance-2026-12-30.md)
and [series resistance](flat-spice-series-resistance-2026-12-30.md)
references establish why the option records matter. Two further
authored software controls used isolated ngspice workers:

- A 1 kΩ / 10 nF RC at 1 kHz: a locally authored included file with
  a 1 kΩ load, addressed by `.inc, "…"`, changes OUT magnitude
  from 0.9980319045 to 0.4997534424 V/V. The importer does not read it.
- A 10 kΩ resistor feeding a diode at 0.7 V: nominal DSI
  (`IS=1e-12 N=1`) produces 0.441461635 V; the attached comma
  form `.model, DSI D(IS=1e-5 N=1)` produces 0.052044689 V.
  The model must not be replaced with the built-in approximation.

The actual Markdown guards cover eight attached records, each before
and after both backtick and tilde fences with CRLF line endings.
All 48 combinations of the four Markdown HTTP projections, both
mounts, three adverse records and both positions now return a
line-specific refusal before graph/export. Plain and fenced file-card
diagnostics retain the directive spelling without echoing an attached
filename. A heading, ordinary prose, a non-circuit code example and
comment records stay readable.

The regression failed 84 subtests at baseline. After correction, 36
focused Python checks passed, including actual ngspice witnesses and
earlier plain-text dependency/option tests. Reproduce with
`python -m unittest tests.test_markdown_spice_record_boundary`.
No new grammar, model-file resolution, hardware or browser
qualification is implied.
