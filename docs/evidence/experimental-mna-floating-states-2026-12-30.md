# Experimental oriented floating-capacitor states

[Roadmap](../roadmap.md) · [Two-state reducer](experimental-mna-two-state-2026-12-30.md) · [Feedback cross-check](experimental-mna-feedback-export-2026-12-30.md) · [Regression](../../tests/test_experimental_mna_branch_states.py)

Base: `fcd6f8c5eedc4b07b853e420d57d63995ca533b0`.

The original grounding-only reducer rejected floating capacitors.
This separate experimental entry point retains the oriented original
capacitor branches in the MNA receipt, verifies that their incidence
matrix reconstructs the stamped capacitance matrix, and chooses
one or two independent branch-voltage coordinates. Completing the
incidence rows with unit rows yields an invertible coordinate
transform. Congruence transformation of the MNA system preserves
KCL and produces a diagonal capacitance matrix with the original
capacitances in the first rows. The same algebraic elimination and
bounded one/two-state Vult generators are then used.

The probe API supports individual source node voltages or signed
capacitor voltage drops. Reversing one capacitor's declared terminal
orientation reverses that branch probe and leaves the node responses
unchanged. A parallel/redundant branch set, inconsistent stamped
capacitance evidence, dependent voltage-source constraint or unknown
capacitor probe fails explicitly. Existing grounded-only APIs keep
their original conservative scope; no Studio dispatch is changed.

## Authored reference fixtures

A single floating 47 nF capacitor in series with a 10 kΩ load is
checked against the independent high-pass expression
`H=sRC/(1+sRC)`, with capacitor drop `1-H`.
A second fixture uses successive floating capacitors 47 nF and
68 nF, with 10 kΩ and 20 kΩ shunts at the respective nodes.
For the latter, independent KCL defines
`y1=s*C1, y2=s*C2, a=1/R1+y1+y2, d=1/R2+y2`,
`det=a*d-y2*y2`, `Vm=y1*d/det`, `Vout=y1*y2/det`.
The signed capacitor probes are `1-Vm` and `Vm-Vout`.

The two node and two capacitor probes are compared at the bilinear-
mapped frequencies corresponding to 20, 100, 500, 1000, 4000, 12000
and 20000 Hz at 48 kHz. The checked actual CLI exports both fixtures
and independently verifies them. Vult 0.4.15 JavaScript and C++
(binary32, FMA disabled) process 8,192-sample impulses.

| Check | Result |
| --- | ---: |
| Four two-capacitor probes vs closed form | 1.71e-15 V/V peak |
| Two node probes vs ngspice | 5.99e-10 V/V peak |
| Swapped capacitances, peak over all probes | 0.172 V/V |
| Single-capacitor compiled JS vs existing CLI JS | 1.39e-17 V peak |
| Two-capacitor compiled JS vs existing CLI JS | 3.00e-13 V peak |
| Compiled JS vs mapped ngspice, single/two | 4.58e-10 / 5.01e-10 V/V |
| Compiled C++ vs JS, both | passed 1e-7 V absolute gate |

Run `python -m unittest discover -s tests -p test_experimental_mna_branch_states.py -v`.
All four additional tests and 23 experimental MNA tests passed,
including orientation, swapped-value, conflicting-evidence, direct
constraint and redundant-branch controls. The generator's existing
rounded-coefficient gate remains in place.

This is not permission to accept arbitrary capacitive loops,
external device models or arbitrary graph uploads. The next step
is to evaluate a bounded automatic conversion cross-check for
these existing supported topologies, with a fail-closed dispatch
and no weakening of their separate precision and reference gates.
