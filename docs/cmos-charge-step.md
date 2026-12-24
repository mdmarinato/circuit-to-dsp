# One-node inverter with implicit terminal charge

This lab-only model advances one unknown output voltage with backward
Euler. Two declared reverse-biased bottom junctions share the output:
the output is the cathode of its junction to ground, and the anode of
its junction to the fixed positive rail. The declared external shunt
capacitor also contributes charge. The ideal MOS1 channel currents and
resistive load are evaluated at the new voltage; the imposed gate, rail
and midrail load reference are not solved unknowns.

For each step the solver brackets the monotone residual over the rail
interval:

```text
( Qout(new) - Qout(old) ) / dt - I_into_out(new) = 0
```

The two junctions use the qualified [pair-charge primitive](reverse-junction-charge.md),
not a capacitance frozen at the initial bias. Each named terminal
transfer is paired with an equal/opposite transfer on its other node.
The caller supplies the preceding output voltage and ending gate
voltage. No simulator, file, random or persistent state is used by the
solver. The separate initializer solves the DC-loaded operating point;
it is not a zero-charge initializer.

The independent literal ngspice deck in `tests/test_cmos_charge_step.py`
uses sourced/bulk-tied ideal channels, explicit outside diodes with
depletion charge, a loaded single output, and a prescribed gate ramp
through both transitions. It compares 13 µs of OUT voltage with an
adaptive Gear reference capped at a 0.25 ns timestep. The same trace
gives 6.062 mV peak error at a 2 ns backward-Euler step and 3.034 mV
at 1 ns; testing a 4 ns step produced 12.101 mV and did not meet the
fixed 8 mV gate. At the two passing rates, maxima were 4.72e-16 A
KCL residual and 1.62e-27 C terminal charge closure error. Integrated
conductive and displacement charge also agree. Deliberately omitting
both junctions at 1 ns yields 1.423 V peak voltage error.

Reference deck SHA-256:
`f6e776bc91d42e51fc1eed950bedba6e750701b8181152de81167501762f3afa`.

```sh
PYTHONPATH=tests:. python -m unittest test_cmos_charge_step
```

This establishes conservation and convergent voltage for two junctions
coupled through **one** loaded state. It does not prove the
[Sandia startup case](xyce-4049-reference.md): the original circuit's
floating feedback capacitor, interstage unknowns, internal series
resistances, moving-gate overlap and other device terms, source
initialization, and multivariable step convergence are absent.
No product routes, exports, or audio behavior change.
