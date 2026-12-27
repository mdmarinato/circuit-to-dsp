# Integrated two-stage ideal CMOS startup lab

This pure offline solver advances three coupled unknown node voltages:
STAGE1 and OUT (the two inverter drains), and TIMING. The timing
capacitor is explicitly between OUT and TIMING. Two independently
declared ground capacitors at the stage drains regularize the model.
The gate bridge resistor terminates in an ideal unloaded gate, so
INPUT equals TIMING and no current flows through that resistor. This
scope has four static Level-1 channel laws, source-tied bodies, a
constant 3.3 V supply, and **no** intrinsic device charge, body current,
device series resistances or output load. None of those omissions are
claimed appropriate for a target physical design.

The solver uses backward Euler with a coupled capacitance stamp and
analytic current Jacobian. Each step uses bounded damped Newton
iterations; an unbracketed drain-domain excursion or convergence
failure gets refused, not clipped or replaced by another result.
The selected gate model can accept the TIMING node outside the rails
without current; the drain nodes must remain in-rail. The DC branch
uses the independently qualified ideal fixed point; zero-charge starts
all three *external dynamic state variables* at 0 under the same
already-declared DC rail. No power ramp, random kick, preset phase,
artificial clock or periodic reinitialization is applied.

The fresh independent literal ngspice reference in
`tests/test_cmos_two_stage_start.py` covers 18 µs in both OP and UIC
modes. SHA-256 of the authored deck is
`8cbb98fe9b1de030a28dba7a0179156ce8246f3c4ef6e63bd6a6351c1f52450f`
for OP and
`904f76721785ed42d5487f7dd0c836ce8f97306bf647c5e2e9d558b59dba06fc`
for UIC. OP stayed fixed (STAGE1 and TIMING about 1.537784 V and
OUT about 2.726539 V); no rising edges appeared. The distinct cold
trace produced two rising OUT crossings at 1.65 V, at about 3.7640
and 15.7657 µs, while TIMING spanned roughly −1.588 to +4.644 V.
This is evidence of autonomous transitions and one measured interval
in an authored ideal fixture, not indefinite oscillation or a hardware
frequency specification.

At full three-node cold-trace resolution, the maximum voltage errors
were 19.402 mV at 0.2 ns and 9.596 mV at 0.1 ns. The four compared
edge times are all within 0.80 ns. KCL residual remained below
5e-11 A and total modeled terminal charge mismatch below 5.77e-28 C.
Coarser 2/1 ns trials gave 196.1/97.9 mV at steep edges and did not
meet the unchanged 25 mV trace gate. The shunt-capacitor mutation
produces one rising crossing instead of two and a peak error of about
2.724 V relative to the floating-capacitor reference.

```sh
PYTHONPATH=tests:. python -m unittest test_cmos_two_stage_start
```

This advances the integrated floating-timing and initialization
subproblem only. The [original CD4049 case](xyce-4049-reference.md)
still needs its internal series/device parasitics, geometry defaults,
all associated charge histories, and a conservative solver qualified
on the original network. No app, raw input, export, audio, or hardware
behavior changes.
