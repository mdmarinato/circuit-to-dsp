# KiCad visible value versus simulator override

An ordinary KiCad XML component could previously carry a simulation
parameter while the converter projected only the visible value.

Using the repository's authored RC schematic, add the property
`Sim.Params` with value `r=100k` to R1. Its visible value remains
10k. KiCad CLI 10 generated both XML and SPICE from the same
schematic bytes. The XML contained the original 10k value and
the explicit simulator field/property; the SPICE export used
R1 = 100k instead of 10k. With 100 nF, the magnitude at 1 kHz
changes from approximately 0.157177 to 0.0159135, as confirmed
by independent ngspice and the RC closed form. The previous
ordinary XML reader silently returned 10k for both.

The generic single-sheet projection now refuses nonempty
unsupported simulator settings at the matching instance or
library declaration. This includes simulator parameters,
alternate device/model selectors, pin mappings, legacy
Spice_ and Spice. names, and conflicting/nested field forms.
A supported stock literal two-terminal R/C/L declaration and
identity pin map are permitted; the authored R1 identity
declaration was exported by KiCad and reproduced the plain
SPICE deck. Declaring all three identity models on the authored
series RLC fixture also produced byte-identical SPICE exports
and identical normalized XML graphs. Existing exact stock
rheostat fields and the stricter passive-boundary profile are preserved.
Empty unused fields do not become overrides.

The native Studio route returns a structured inspection-only
diagnostic identifying the component and field, and no new graph,
netlist, Vult or audio. The CLI refuses before publishing files.
The user should verify the intended simulator model rather than
remove evidence to force an unrelated DSP conversion.

    PYTHONPATH=tests:. python -m unittest test_kicad_sim_overrides -v

The initial regression had twelve failing native/CLI/HTTP subcases.
The expanded controls include alternate device and nonidentity
pin maps. Local KiCad export is tested in isolated XDG directories;
the HTTP route reads the uploaded XML only. This is software
model-selection evidence, not physical equivalence.
