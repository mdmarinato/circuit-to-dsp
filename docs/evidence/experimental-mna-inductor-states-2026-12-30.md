# Experimental oriented inductor-current states

[Roadmap](../roadmap.md) · [Floating capacitor states](experimental-mna-floating-states-2026-12-30.md) · [R/C CLI receipt](experimental-mna-cli-receipt-2026-12-30.md)

Base: `fb727c5a356dc08b90c36302401798f45bea67d4`.

The experimental MNA assembler now stamps an ideal positive,
finite inductance as a new branch-current unknown. Its orientation
follows the first terminal to the second: node KCL records current
leaving the positive terminal and the branch equation is
`L di/dt = V(positive) - V(negative)`. The physical inductance
and orientation are retained independently in the branch evidence.
Mismatched storage matrices or reversed stamp evidence fail closed.

The experimental `reduce_independent_storage` API preserves up
to two independent states: capacitor voltage drops and/or inductor
currents. A congruence transform retains each oriented storage
coordinate, and the existing trapezoidal reduction and target
coefficient stability gates remain in force. Capacitor-only APIs
still reject inductors. A source-degenerate, redundant or undamped
set of states cannot qualify merely because it can be discretized.

## Independent checks

Five existing examples exercise series RL, series RLC low/band/high
pass and a shunt parallel resonator. For the series fixtures the
independent current equation is `I = 1 / (R + sL + 1/(sC))`
(or the same expression without the capacitor term for RL).
For the parallel resonator `Vout = 1/(1+R(sC+1/(sL)))`.
The tests compare the node voltages to closed-form and native ngspice
responses and check the inductor current against the analytic
equations and the native node voltages using the series resistor
or shunt inductor impedance. The capacitor drop is verified where
present. Reversing the inductor terminals flips its current probe
without changing the output; doubling the inductance is detected.

The fixtures use the same seven fixed bilinear-mapped AC frequencies,
8192-sample impulse at 48 kHz, pinned Vult 0.4.15 and actual compiled
JavaScript and native C++ float32. The existing independently-gated
product export is not changed. Measured peak differences:

| Circuit | Product/experimental JS impulse (V) | Experimental JS/ngspice response (V/V) |
| --- | ---: | ---: |
| Loaded RL | 2.72e-13 | 5.29e-10 |
| Series RLC low pass | 1.17e-11 | 3.69e-9 |
| Series RLC band pass | 3.37e-12 | 3.44e-10 |
| Series RLC high pass | 1.54e-11 | 4.50e-9 |
| Parallel resonator | 4.79e-13 | 4.80e-10 |

The maximum inductor current difference against the analytic
reference was 3.23e-18 A/V. Native C++ float32 also matches JS and
ngspice within the predeclared tolerances. Four focused tests include
the five-example compiled comparison and orientation, nonfinite
inductance, evidence tampering, pure undamped LC and capacitor-only
rejection controls.

```sh
python -m unittest discover -s tests -p test_experimental_mna_inductor.py -v
```

This is finite, bounded ideal linear simulation evidence, not
measured magnetic behavior, physical hardware, DAW or browser
verification. The CLI `--mna-audit` and frozen corpus retain their
existing R/C-only scope. Mixed-state audit coverage must be evaluated
separately before any change to that scope.
