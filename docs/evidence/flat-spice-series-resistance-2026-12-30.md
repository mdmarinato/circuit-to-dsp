# Implicit series resistance boundary

The flat importer previously dropped ngspice's Rseries option. The
following authored RL low-pass is a measurable counterexample:

```spice
Authored RL low-pass
VIN in 0 AC 1
L1 in out 10m
R1 out 0 1k
.end
```

Independent fresh-process ngspice AC magnitudes at 1 kHz:

| Additional card before .end | Magnitude |
| --- | ---: |
| None | 0.998031904503645 |
| `.options rseries=1k` | 0.499753442381931 |
| `.options (rseries=1k)` | 0.499753442381931 |
| `.options,rseries=1k` | 0.499753442381931 |
| `.options notrseries=1k` | 0.499753442381931 |
| `.options rseries` | 0.998030910396916 |
| `.options rseriesfoo=1k` | 0.998030910396916 |
| Continued `+ rseries=1k` with `.options` | 0.499753442381931 |
| Commented assignment | 0.998031904503645 |

The values agree with the explicit series resistor calculation
`1000 / hypot(1000 + Rseries, 2*pi*1000*0.01)`; the bare and
suffix cases behave as a 1 milliohm series resistor in this
ngspice build. An explicit 1 kOhm series resistor in the authored
control matches the implicit 1 kOhm case. This does not establish
behavior for all SPICE implementations or physical inductors.

Rseries is therefore refused before graph, Vult or WDF projection,
including the bare switch and containing names, not silently treated
as a solver tolerance. Original line numbers are retained. Commented
mentions and ordinary settings remain accepted. No implicit component
is invented, and existing MNA topology admission is unchanged.

The independent numerical control, plain/Markdown refusal variants
and all five HTTP routes at both mounts are reproducible with:

    PYTHONPATH=tests:. python -m unittest test_spice_series_resistance_option -v

The previous importer accepted sixteen active plain/Markdown cases;
the two continued cases gave an unrelated invalid-component error.
All ten HTTP route/mount pairs previously returned success instead of
the dedicated refusal. No hardware measurement or DAW test is implied.
