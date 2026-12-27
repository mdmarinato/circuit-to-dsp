# Floating timing capacitor with two unknown node voltages

`circuit2vult.floating_cap_step` is an offline two-node linear R/C
subproblem. It exposes a typed circuit, DC initialization, capacitance
stamp, and pure implicit-step callable. Each node has a separate
time-varying resistive drive, and the two nodes share a resistive
bridge and a floating capacitor. Ground capacitances are explicit and
may both be zero. They are never substituted for the floating part.

The capacitance stamp, in farads, is:

```text
[ Ca + Cf    -Cf     ]
[   -Cf      Cb + Cf ]
```

The two node increments solve the backward-Euler system
`(C + dt*G) * delta = dt*I_into_nodes_at_prior_voltages`, using the
drive values at the end of the step. Evaluating the positive
determinant without subtracting nearly equal terms gives a stable
2×2 solve even when the link dominates. Plate transfers are
`+Cf*(delta_a - delta_b)` and its exact negative. The report computes
transfers from the voltages actually returned to the caller and checks
KCL at both nodes. A pure common-mode displacement changes no
floating-capacitor charge.

The independently authored ngspice deck in
`tests/test_floating_cap_step.py` starts with two unequal drive
voltages and applies different piecewise-linear transitions, so
common mode and differential voltage both change. Its two node traces
contain 26,032 reference points through 13 µs. At 4 ns, maximum
voltage errors (A/B) are 0.859/0.656 mV; at 2 ns, they fall to
0.430/0.329 mV. Peak KCL residual is 1.81e-16 A and peak total
terminal charge error is 3.03e-28 C. Replacing the floating capacitor
with a shunt to ground changes the reference by up to 0.908 V;
a positive off-diagonal stamp would also create spurious charge in
the pure common-mode control. The owned reference text SHA-256 is
`b8d30b957c5de8dc690125d7e8cd87764fc57c8fa3d4f24476f7ac200a22af02`.

```sh
PYTHONPATH=tests:. python -m unittest test_floating_cap_step
```

This clears a two-unknown **linear capacitor** subproblem only.
It does not connect the [nonlinear one-node inverter step](cmos-charge-step.md)
to this matrix, qualify a four-MOS source or its parasitics, or solve
the [Sandia oscillator startup](xyce-4049-reference.md).
No product routes, export controls, or audio behavior change.
