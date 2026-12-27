# Flat SPICE conditional topology boundary

The generic importer used to keep a load resistor from a false SPICE branch
and produce the same DSP as if that resistor were unconditional. It now
refuses conditional topology before deriving the circuit graph or an export.

## Owned operating-point control

Run the following authored deck in ngspice and read `v(out)`. Then remove
only `.if (0)` and `.endif`, keeping the resistor. This is an electrical DC
comparison, not a sound or hardware test.

```spice
Owned conditional control
Vin in 0 1
R1 in out 1k
C1 out 0 10n
.if (0)
R2 out 0 1k
.endif
.op
.end
```

The native operating point is **1.0 V** with the false condition and
**0.5 V** with the resistor unconditional. ngspice also accepts the compact
form `.if(0)`; the importer reports its opening line too. This agrees with the DC
open capacitor and equal-resistor divider calculations. The Studio
control uses the same R/C network with implicit input and checks refusal
on five endpoints under each HTTP mount. Unconditional input and a
comment mentioning a directive still work. No conditional evaluator,
new DSP profile, or external circuit approval is implied.
