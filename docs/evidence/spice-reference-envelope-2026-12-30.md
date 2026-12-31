# Complete independent reference deck envelope

Both AC and DC/PWL reference builders formerly dropped the first
and last lines unconditionally. An incomplete authored benchmark
could therefore produce a valid measurement of the wrong circuit.
This is independent of the importer's own wrapper validation.

For the authored deck:

```spice
.netlist
R1 in out 1k
C1 out 0 10n
R2 out 0 1k
.end
```

the measured OUT magnitude at 1 kHz is 0.499753442381931.
Removing only the final .end made the old AC builder omit R2;
the resulting magnitude was 0.998031904503645, the unloaded RC.

For a zero initial sample followed by 31 samples of 0.25 at
48 kHz, the independent PWL measurement at the last sample was
0.125 for the complete circuit and 0.25 for the incomplete circuit.
These are actual fresh-process ngspice reference measurements,
not a numerical comparison against the generated DSP.

Both builders now validate one complete .netlist/.end envelope
before removing those delimiters. Missing endpoints, nested or
early delimiters, content outside the wrapper and empty decks
fail before launching any worker. Ordinary leading, trailing and
interior blank lines are harmless. Complete canonical decks
produce exactly the same AC reference bytes.

    PYTHONPATH=tests:. python -m unittest test_spice_reference_boundaries -v

The baseline regression failed all eight malformed-wrapper cases
and the blank-line case; the actual loaded and unloaded numerical
controls passed. No public import or DSP topology is expanded.
