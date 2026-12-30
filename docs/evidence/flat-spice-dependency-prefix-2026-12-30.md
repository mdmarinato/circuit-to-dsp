# ngspice file-card prefix semantics

Independent local ngspice accepts not only the canonical
.inc / .lib cards but any token beginning with
.inc or .lib in the measured examples: .incl,
.inclu, .includ, .includefoo, .incidental,
.libr, .libra, .library, and .libjunk.
The prior typed importer rejected only three exact spellings
and projected these variants while dropping their dependency.

The authored temporary include/library files in the regression
add a 1 kOhm output load to a 1 kOhm / 10 nF RC reference.
The unloaded circuit measures 0.998032 V/V at 1 kHz; every
tested prefix variant measures 0.499753 V/V, confirming that
ngspice resolves the additional component. The typed importer
must never resolve a dependency, even for an accepted-looking
circuit or a simulator abbreviation.

Both raw dispatch preflight and typed netlist parsing now
reject the full case-insensitive .inc / .lib prefixes.
Diagnostics preserve the original source line and card, without
opening or returning a referenced filename. Full-line comments
remain comments. The tests only read temporary files authored
for this test and the explicit isolated ngspice reference.

    python -m unittest discover -s tests -p test_spice_dependency_prefix.py -v
    python -m unittest discover -s tests -p test_spice_dependency_dispatch.py -v
    python -m unittest discover -s tests -p test_text_netlist.py -v

The first regression had 36 failed subtests before the fix.
After the fix, three prefix tests, three dispatch tests and
nineteen text-netlist tests pass, including five HTTP routes on
both mounts. This does not resolve external libraries, change
the supported graph or expand the export profile.
