# Explicit unloaded KiCad boundaries

A stock `Connector:Conn_01x01_Pin` or `Connector:TestPoint` can serve as an
**unloaded** boundary marker for an otherwise supported, single-sheet,
stock literal R/C/L circuit. This is not an automatic recognition rule for
all test points, and it does not infer an attached cable, probe, source
impedance, load, or fixture. Put any circuit impedance you need in the
schematic as supported electrical components.

In KiCad, set the symbol field `C2D.PassiveBoundary` to `IN`, `OUT`, or
`GND`. Use the matching symbol value and net label: `IN`/`VIN`,
`OUT`/`VOUT`, or `GND`/`0`. Exactly three distinct role nets must be
present, but they do not each require a physical marker. Export the
schematic as KiCad XML. The projection requires corroborating stock pin 1
metadata; missing, extra, conflicting, unconnected, or power contacts
are not converted. Bare labels, exported simulation overrides, or explicit
simulation exclusions do not qualify. This imports the physical connectivity
and literal values present in the supplied XML. It does not execute the KiCad
simulation profile, and the XML exporter can omit schematic simulation flags.
The original contact, role, symbol, net and source digest remain in the
graph as `native_passive_boundaries` and `native_ports`; markers are not
electrical components in the generated circuit.

The authored 6.8 kΩ/47 nF example in
`tests/test_kicad_passive_boundary.py` is compared with an independently
written ngspice deck at 64 points from 20 Hz to 20 kHz at 48 kHz with
bilinear frequency mapping. The regression also changes the reference
resistor by a factor of ten to confirm the comparator detects loading
or behavior changes of that scale. This is a numerical verification of
the stated ideal reference, not a bench measurement.

## Simulation versus wiring exports

The KiCad XML wiring export can list a component whose **Exclude from
simulation** flag is set. In the checked KiCad 10.0.8 RC fixture, the
capacitor still appears with both terminals in XML while the SPICE export
from the same source omits it. An ordinary XML import cannot recover that
missing flag. Check the intended variant against the SPICE export before
using the Studio result as simulation evidence. If a part or its library
explicitly declares an exclusion in the uploaded XML, Studio leaves the
previous circuit active and offers inspection only. It does not choose
which parts to remove or silently model an excluded part.

For supported literal passive circuits, compare the two exports without
executing either input:

```sh
python -m scripts.check_kicad_passive_pair design.xml design.cir
```

The report pins both file hashes and separates missing parts, exact decimal
value differences and changes to shared net contacts. The helper does not
guess why a part is missing. It recognizes IN, OUT and GND by their labels
and maps unique internal nets by their component incidence, so KiCad's
SPICE spelling of an internal net can differ. For a two-terminal passive,
reversing its terminal order does not change incidence. The exit codes are
0 for a match, 1 for a mismatch or ambiguity, and 2 for an unsupported input.
This narrow offline check accepts no model cards, analysis controls, or
subcircuits; a match does not prove that the files came from the same source
revision, that hardware matches, or that the conversion sounds the same.
