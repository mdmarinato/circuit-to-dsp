# Independent current and controlled-voltage MNA checkpoint

[Roadmap](../roadmap.md) · [Previous MNA checkpoint](experimental-linear-mna-2026-12-30.md) · [Regression](../../tests/test_experimental_mna_controlled.py)

Base: `46e4ae345a32fe99cd71fa3f91e46402d9ff7f1a` (first checkpoint).
The experimental assembler now supports ideal independent current (I)
and differential voltage-controlled voltage (E) elements. Previously,
both were deliberately blocked instead of silently omitted.

Independent voltage inputs precede current inputs in the matrix B.
The result exposes their exact order as `input_sources`. Independent
voltage sources precede E output branch currents after the node
voltages; `voltage_sources` exposes that order. Positive source current
flows from the first terminal to the second. E introduces a separate
branch-current unknown and a differential voltage constraint. Unknown
element stamps and ambiguous source names still fail explicitly.

## Independent authored fixture

A unity AC input drives a 1 kΩ / 3 kΩ divider. A gain-two E source
senses input minus divider voltage and drives a floating two-node
output. Each output has a separate parallel RC load (4 kΩ / 33 nF,
8 kΩ / 68 nF). An independent 120 µA AC current is injected into the
negative output. No device model, rails or physical measurements are
implied.

Let `Yp = 1/Rp + j*2*pi*f*Cp` and `Yn = 1/Rn + j*2*pi*f*Cn`.
The independent supernode identities are
`Vp - Vn = 0.5 V` and `Yp*Vp + Yn*Vn = 120 µA`.
The closed form and an ngspice E/I deck both cover 20, 200, 1000,
4000, 12000 and 20000 Hz, with complex probes at the divider and both
outputs.

| Evidence | Maximum difference |
| --- | ---: |
| Against closed form | 1.20e-16 V |
| Against ngspice | 4.73e-10 V |
| Reversed current mutation vs ngspice | 0.640 V |
| Reversed control mutation vs ngspice | 0.673 V |

The gate is 1e-7 relative or 2e-8 V absolute (combined tolerance) against
ngspice, with mutations exceeding 0.1 V. DC checks separately verify a
current-only floating branch, a ground-first VCVS, branch-current signs
and rejection of colliding source names.

Four new tests failed on the predecessor and all eight experimental
MNA tests now pass. Run
`python -m unittest discover -s tests -p 'test_experimental*py' -v`.
The existing finite-amplifier export regression also passes independently;
that is not a compiled qualification of this experimental prototype.

This checkpoint does not enable a new Studio input profile or claim
Vult generation, plugin, device or hardware equivalence. The next
acceptance step is a bounded, independently checked state elimination
and actual compiled kernel for a limited authored topology.
