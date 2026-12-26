# Scientific-notation RC import

The plain and Markdown import paths formerly rejected valid component
values such as `1e3` and `1e-8` even when the same circuit accepted decimal
notation. Both now share the existing KiCad-style bounds on exponent
literals. The exponent spelling is normalized to fixed decimal before
the graph is compiled. This does not enable expressions or more devices.

## Native numerical control

Use this owned RC deck in ngspice, then repeat using `1000` and
`0.00000001` for R1 and C1:

```spice
Owned RC scientific notation comparison
Vin in 0 AC 1
R1 in out 1e3
C1 out 0 1e-8
.ac lin 3 1000 3000
.end
```

The native output magnitudes at 1, 2, and 3 kHz were 0.998031904504,
0.992196615394, and 0.982694525490 respectively, with byte-identical numeric
output for the two spellings. The largest difference from the analytic
RC response was below 3e-16. This checks the literal semantics in SPICE,
not the bilinear DSP's frequency response.

The product test uses the passive network with an implicit input. It
checks that decimal and exponent forms have identical Vult source and
exported netlist, that Markdown line provenance is preserved, and that
out-of-range literals do not export. This is not a broad SPICE importer
or physical measurement.
