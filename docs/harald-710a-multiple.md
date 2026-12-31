# Harald's 710A passive multiple: joint, whole-drawing ideal reference

The already registered Haralds Werk source index links the [S700 clone 710A
Multiple project page](https://haraldswerk.de/Roland_S700_clone/S700_clone_710A_Multiple/S700_clone_710A_Multiple.html).
The official documentation archive contains
`S700_710A_Multiple_Jack_101_schematic.pdf`, labeled V 1.0.1, a single sheet
exported from KiCad 10.0.8. The [receipt](../database/source-revision-audits/harald-710a-186.json)
identifies both archive and exact PDF bytes. No external schematic image or
native source is redistributed; no redistribution rights were established.

The whole drawing has ten numbered jack components, three contacts per
jack. Con_1 through Con_5 share pin 1 on one bus; Con_6 through Con_10 share
pin 1 on the other bus. Pin 2 of each is explicitly marked no-connect; all
ten pin 3 contacts have common ground symbols. The power flag is a
nonphysical ground marker. All thirty numbered contacts are accounted for:
twenty connected, ten explicitly no-connect. The reviewed PDF identity and
vector segments of both buses, all tip connections, NC crosses and sleeve
ground symbols are independently checked. This is a **reviewed complete
drawing**, not an original native CAD file or continuity measurement.

## Independently measured ideal digital comparison

Model one driver on each bus, finite external 1 kΩ and 220 Ω source
resistances and explicit unequal load or open state for every other port.
These terminations are external bench assumptions, not components added
to the original drawing. The exact source has no active components; the
model is an ideal wire graph and does not model jack contact or cable
resistance/capacitance, grounding impedance, or conflicting multiple
voltage sources.

Each of the 25 possible pairs of driver positions was evaluated using an
independently wired ngspice reference with ten named pin nodes, separate
zero-volt wire links and two independent AC basis sources at 20, 1000 and
20000 Hz. Actual Vult-generated JS and C++ binary32 joint callbacks then
processed 13 vectors (zero, ten isolated positions and two
simultaneous vectors) and observed all ten ports per callback. Both use
the unchanged predeclared absolute tolerance of 1e-7 V.

| Result | Value |
| --- | ---: |
| AC reference values | 1,500 |
| JS output observations | 3,250 |
| Native output observations | 3,250 |
| Maximum JS error | 6.409e-14 V |
| Maximum native binary32 error | 7.129e-9 V |
| Deliberately swapped bus output error | 0.2213 V |

Reset repeats were identical. Unsupported driver states, implicit loads
or invalid source resistance are refused by the source builder.
Multi-driver loading, actual physical audio and arbitrary hardware are
outside the measured model. The case is registered as a whole-drawing
ideal multiport reference, **not** a playable mono catalog entry, shipping
plugin, or physical 1:1 certification.

Reproduce with the PDF from the exact official archive:

```sh
python scripts/check_harald_710a.py --source /path/to/S700_710A_Multiple_Jack_101_schematic.pdf
python -m unittest tests.test_harald_710a
```

## Studio joint reference

The library now links to a separate [whole-circuit numeric reference](../web/harald-710a.html)
rather than loading a reduced mono effect. The page preserves all ten
observable port voltages and permits selecting each of the two driver
positions, with bounded technical input voltages and the same fixed
external terminations as the qualified bench. The generated selectable
Vult JS callback was compared directly with the independent ngspice
references in all 25 pairings (3,250 output values, maximum error 6.409e-14 V).
See the [web callback receipt](../database/source-revision-audits/harald-710a-187.json).

The offline page and JS are served as exact static bytes on both HTTP
mounts. Node control-flow tests cover all driver selections and invalid
inputs, including clearing stale results. A real-browser regression is
included in the normal Studio CI check for both mounts and standalone at
narrow and desktop widths; the local Chromium executable was unavailable,
so no local browser or deployed-site validation is claimed.

```sh
python scripts/build_harald_710a.py --check
python scripts/check_harald_710a_studio.py
python -m unittest tests.test_harald_710a_web
node --test tests/test_harald_710a_studio.cjs
```
