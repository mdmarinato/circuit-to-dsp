# Decorated SPICE termination boundary

A plain or wrapped flat deck could previously treat the decorated
SPICE terminator as an unknown directive and import active records
that ngspice never loaded. An authored RC divider provides a direct
reference:

```spice
Authored RC
VIN in 0 AC 1
R1 in out 1k
C1 out 0 10n
.end;comment
R2 out 0 1k
.end
```

The actual AC measurement at OUT, 1 kHz, was 0.998031904503645.
Removing the early decorated terminator gave 0.499753442381931
with the second resistor connected. The same early termination
was observed for .end(), .END,$comment, .end*, .end//comment,
.end+, .end-, and .end" (as well as individual parentheses,
comma and slash in the exploratory control). The .endc negative
control did not stop loading the second resistor; .ends is a
separate hierarchy directive.

Both the flat parser and the independent reference envelope now
recognize the measured punctuation boundary before discarding or
executing any active rows. Plain input may end with a decorated
terminator followed only by comments/whitespace. Explicit project
.netlist/.end wrappers still require their complete delimiter pair.
A decorated terminator outside a selected Markdown block is circuit
content, not prose. Original source line numbers are retained.

The baseline failed 42 subcases (24 plain/wrapped/Markdown variants,
ten HTTP route/mount pairs and eight reference envelope variants).
The exact independent AC controls passed. After the correction,
the reference refuses before starting its worker, the import
refuses before projection, and normal .endc and comment controls
remain unchanged. No hardware equivalence is implied.

    PYTHONPATH=tests:. python -m unittest test_spice_end_boundary -v
