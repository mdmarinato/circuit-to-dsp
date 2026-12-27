# Flat SPICE conductance options

The Studio flat projection does not silently discard an explicit `RSHUNT`
or `GMIN` assignment. It points to the line, including continued options,
rather than substituting a different transfer. It does not simulate uploaded
option cards.

## Owned numerical control

Use the following authored deck in ngspice. Run `op` and read `v(out)`.
Compare the deck as written with one added option at a time before `.end`.

```spice
Owned option probe
V1 in 0 0.7
R1 in out 10k
D1 out 0 ds
.model ds D(IS=1e-12 N=1)
.end
```

| Option | Native output (V) |
| --- | ---: |
| None | 0.441461620 |
| `.options rshunt=1k` | 0.063636354 |
| `.options gmin=1e-3` | 0.063636354 |

The difference is about 378 mV at one test point. This local numerical
probe used libngspice (SHA-256
`8b24e526865425243ee57efa9dcbdde99e7220393eb77a1ab863e849a2e0d761`).
It is not a hardware measurement or an external-circuit qualification.

Product regression: `PYTHONPATH=tests:. python -m unittest test_text_netlist`.
The import rejects both assignments in plain text, wrapped blocks and
Markdown. Commented assignments, ordinary tolerances and `GMINSTEPS` do not
trigger this diagnostic.
