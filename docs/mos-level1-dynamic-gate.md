# Level-1 MOS dynamic gate, reverse-biased drain only

This is an owned numerical fixture, not an adapter or imported model.
The prior [static and initial-state gate](mos-level1-adapter-gate.md)
is separate. The pinned 4049 input remains unsupported.

The device's gate, source and bulk are held at 0 V; its channel remains
off and the drain-body junction stays reverse-biased. A fixed 2.5 V
source charges the initially uncharged drain through an external 7 kΩ
and declared internal RD of 3 kΩ. It is a local initialization test,
not measurement of a physical power rail. The model fixes W=80 µm,
L=40 µm, CBD=200 pF, PB=0.8 V, MJ=0.46, and
CGDO=500 nF/m (40 pF total). No parameter is fit to a trace.

The independent scalar ODE uses `C(v) = CBD/(1+v/PB)^MJ + W*CGDO`
and `dv/dt = (2.5-v)/((7000+3000)*C(v))`, integrated by RK4 with
a 0.5 ns fixed step from zero. It reconstructs the external drain
voltage through the external resistor and the gate current through
the overlap capacitance. The ngspice fixture declares Gear integration,
27 °C, max step 2 ns, RELTOL=1e-8 and ABSTOL=1e-12. The two voltage/current
observables are compared at 800 fixed times (10 ns through 8 µs); no
private simulator node names are needed.

| Variant | Peak external drain error | Peak gate current error |
| --- | ---: | ---: |
| Nominal | 1.667e-7 V | 3.480e-11 A |
| Drop CBD | 0.952 V | 2.022e-4 A |
| Halve W | 0.0861 V | 1.895e-5 A |
| Drop CGDO | 0.185 V | 4.185e-5 A |
| Halve RD | 0.306 V | 7.394e-6 A |

```sh
PYTHONPATH=tests:. python -m unittest test_mos_level1_bounds test_mos_level1_dynamic
```

Source SHA-256 of the owned nominal textual SPICE fixture:
`ddf27da2af17e5d912b8ca865a166faeb3aaf14f315af2b3eefaef122757232b`.
There is no C compiler or DSP output in this gate: the only compiled
solver used is the existing ngspice library, checked against the
independent numerical reference. No simulator output is committed.

The fixture does not distinguish source current, moving-source overlap,
bulk overlap, source-bulk capacitance, PMOS, channel switching, internal
RS, forward diode current, or multidevice feedback. Do not drop or infer
those terms. A future bounded inverter test must exercise them and its
initial-state branches before attempting the full external oscillator.
