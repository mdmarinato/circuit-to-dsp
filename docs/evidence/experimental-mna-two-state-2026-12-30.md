# Coupled two-state MNA kernel and target precision gate

[Roadmap](../roadmap.md) · [One-state checkpoint](experimental-mna-kernel-2026-12-30.md) · [Reducer](../../circuit2vult/vultgen/linear_kernel.py) · [Regression](../../tests/test_experimental_mna_two_state.py)

Base: `5a2937f39722da758cce724746221b42bfe716fd`.

The experimental reducer now retains two independent positive
grounded-capacitor voltage states and eliminates only algebraic
variables. It preserves their mutual conductance and all selected
voltage observations. It rejects floating or dependent capacitor
states, unstable continuous damping, an ill-conditioned trapezoidal
solve, and excessive coefficient or pole bounds.

The generated Vult updates both states from their previous values
before assigning either state. The 2 by 2 transition matrix must also
satisfy the exact Jury inequalities over a conservative coefficient
rectangle derived from the existing Vult decimal and native float32
bounds. This is a sufficient condition for stability of the rounded
matrix, not a proof of every finite-precision execution or every
hardware device. A deliberately cancellation-sensitive matrix
has binary64 poles close to 0.8 and 0.9, yet float32 coefficient
rounding moves its poles outside the unit circle. The interval gate
rejects it; a nonsensitive stable matrix passes.

## Independent authored two-node model

A 0.8 mS ideal differential controlled current source receives one
quarter of the unity input (2 kΩ / 6 kΩ divider). It drives a 12 kΩ /
47 nF grounded load coupled through 3 kΩ to an 8 kΩ / 68 nF grounded
load. A gain-0.5 controlled voltage output observes the second state
minus input across an explicit 10 kΩ load. The independent analytic
reference uses the two-node KCL determinant with a 200 µA drive
into the first state; the separate ngspice deck uses standard G and
E elements. The comparison uses the two internal state voltages and
the output at 20, 100, 500, 1000, 4000, 12000 and 20000 Hz, after
bilinear frequency mapping at 48 kHz.

| Check | Observed or enforced |
| --- | --- |
| Discrete three-probe complex response vs independent form | 3.71e-15 V/V peak |
| Discrete three-probe complex response vs ngspice | 1.31e-9 V/V peak |
| 10× link resistance negative, output | 0.225 V/V |
| Swapped capacitors, upstream state | 0.0864 V/V |
| Swapped capacitors, output alone | 0.00335 V/V |
| Compiled native impulse vs JS | passed 1e-7 V absolute gate |
| Compiled native vs mapped ngspice | passed 2e-6 absolute + 1e-6 relative gate |

The two nominal poles are approximately 0.74873 and 0.96296.
Actual Vult 0.4.15 JavaScript and native C++ (binary32, FMA disabled)
process an 8,192-sample impulse. The JS compiled upstream probe
is separately compared to ngspice with its capacitor-swap control.
The initial output-only 0.02 V/V mutation threshold did not detect
the swapped capacitors. Checking the upstream state preserves that
threshold and catches the swap rather than lowering the gate. This
is why output-only agreement cannot certify the internal graph.

Run `python -m unittest discover -s tests -p 'test_experimental*py' -v`.
All 15 experimental MNA tests passed including four additional
two-state tests. The code remains deliberately experimental, with
no new Studio upload route, no vendor device or full circuit model,
no physical measurement, DAW or browser claim.

Next: test a bounded negative-feedback topology with these
algebraic constraints and compare against the existing export path,
keeping the candidate separate until the coverage and precision
gates support integration.
