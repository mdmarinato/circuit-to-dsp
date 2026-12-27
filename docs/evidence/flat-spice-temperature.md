# Flat SPICE temperature boundary

The flat DSP importer used to emit identical source for a built-in diode with
or without an explicit `.temp 80` line. The emitted model describes a static
junction at 27 °C. This is not a verified hot junction or temperature sweep.

## Independent numeric control

This authored SPICE comparison uses a simple diode with nominal saturation
current and emission coefficient matching the built-in DSI parameters. It
does not measure a physical diode and does not claim that the static DSP
captures all ngspice model behavior. Run this deck locally in ngspice and
repeat with `.temp 80` as the only change:

```spice
Owned diode temperature distinction
Vin in 0 0
R1 in out 10k
D1 out 0 probe
.model probe D(IS=1e-12 N=1)
.options tnom=27 reltol=1e-9
.temp 27
.dc vin 0.5 0.9 0.2
.print dc v(out)
.end
```

Observed with the installed libngspice:

| Input (V) | OUT at 27 °C (V) | OUT at 80 °C (V) |
| ---: | ---: | ---: |
| 0.5 | 0.413224405 | 0.300655387 |
| 0.7 | 0.441461619 | 0.320266175 |
| 0.9 | 0.455479181 | 0.332492992 |

The largest difference on this grid was 122.986 mV. A flat upload using
`D1 out 0 DSI` now refuses the explicit directive before serialization or
DSP export; the same upload without it retains the nominal model. The
regression also checks a full-line comment, a multi-temperature record,
Markdown, and both HTTP mounts. This is not temperature-aware DSP, a claim
about all SPICE options, or a new conversion profile.

## Temperature inside an option card

The prior boundary also missed `TEMP` and `TNOM` on an option card.
The generic importer emitted the same 27 °C diode code even when ngspice
changed the operating temperature or the model's nominal temperature.

In the authored deck above, remove both explicit temperature settings
(`.options tnom=27 reltol=1e-9` and `.temp 27`) and compare at 0.7 V.
The installed ngspice gave these operating-point results:

| Option (one change at a time) | OUT (V) |
| --- | ---: |
| None | 0.441461620 |
| `.options temp=80` | 0.320266174 |
| `.options tnom=80` | 0.596889608 |

Studio now points to the actual option line, including when continued
with `+`. It recognizes the ngspice `.opt` prefix, including `.option` and
`.options`, and preserves ordinary inputs and options mentioned only in
full-line or inline comments. The numerical control does not demonstrate
temperature-aware DSP or qualify a physical diode.
