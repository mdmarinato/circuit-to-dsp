# Two-stage CMOS DC fixed point, offline ideal subproblem

`circuit2vult.cmos_dc.solve_two_stage_dc(TwoStageDC(...))` computes the
rail-bounded operating point of one unloaded topology. It is not wired
into product input, topology inspection, ngspice, or oscillator export.
The solver has no process, file, or global state side effects.

Both stages have source-tied bulks, no gate or junction current, no
series parasitic resistance, no intrinsic charge, and scalar Level-1
channel magnitudes. The model takes normalized beta=KP*W/L and strictly
positive lambda. It rejects threshold sums that permit a both-off
interval. This is not the full Sandia model. The external capacitor is
open in DC. Thus the bridge and feedback branches carry no DC current,
INPUT, STAGE1 and TIMING coincide, and the first-stage drain is its own
gate. A bracketed current balance solves that node, followed by a second
balance for OUT with the first-stage result as its gate. The solver
reports KCL residuals, total rail current and equal/opposite external
capacitor terminal charges computed from the operating-point voltages.

The independently authored four-transistor ngspice fixture in
`tests/test_cmos_dc.py` uses individual W/L/KP geometry and asymmetric
thresholds. Its text SHA-256 is
`799893f258b0b8f01602ae00606328a3567de708d5020a9cc356b3ebfbe35182`.
It gives approximately 2.070550588 V at the first stage and timing node,
0.605551071 V at OUT, and 8.074129764 mA rail current. The solver conserved
±0.996199671 nC on the external capacitor terminals with a 1.735e-18 A
peak KCL residual. Voltages match the independent deck within 3 µV,
and rail current within 5 nA. Deliberately wiring the second-stage gates
to OUT, adding a 1 kΩ output load, or changing the second NMOS beta
produces OUT errors of 1.3201 V, 0.0954 V, and 0.2707 V respectively.

```sh
PYTHONPATH=tests:. python -m unittest test_cmos_dc
```

A solved operating point is not an all-zero charge start. The other
startup branch must preserve declared supply constraints without
loading this charge history, and intrinsic nonlinear charge, leakage,
resistance, and coupled time integration still need qualification.
Neither the product nor the [typed inspector](cmos-startup-inspection.md)
changes its export gate. No audio or external bytes are produced.
