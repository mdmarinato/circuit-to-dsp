# Implicit SPICE shunt capacitance boundary

An authored 1 kOhm / 10 nF RC low-pass with a SPICE
`.options cshunt=1u` assignment previously projected to the same
two-component graph as the unmodified deck. Actual independent
ngspice at 1 kHz measures a magnitude of approximately 0.998032
without the option and 0.155658 with it, matching the added
1 uF shunt capacitance. This is a material change to the
circuit response, not a simulation-tolerance adjustment.

The flat text/Markdown parser now refuses an explicit CSHUNT
assignment in the same options preflight that already refuses
GMIN/RSHUNT and thermal settings. Case-insensitive abbreviated
options cards, continued assignments, whitespace, comma-separated
options, an explicit zero and directives outside an extracted
block are checked. Commented assignments and unrelated option
names remain unchanged.

The negative control was reproduced in the real analysis entry
and all five local HTTP projection routes at both mounts. The
independent ngspice reproduction is isolated in its own subprocess
to avoid retaining simulator option state between unrelated
reference measurements. No arbitrary SPICE source is executed
and the importer never resolves external file dependencies.

    python -m unittest discover -s tests -p test_spice_capacitance_option.py -v
    python -m unittest discover -s tests -p test_text_netlist.py -v
    python -m unittest discover -s tests -p test_text_block_boundary.py -v

Three focused tests, nineteen text-netlist regressions and five
block-boundary tests passed. No new topology or DSP approximation
of the implicit shunt is admitted.
