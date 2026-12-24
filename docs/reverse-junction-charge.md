# Reverse-biased bottom-junction terminal charge

`circuit2vult.junction_charge.ReverseJunction` is an offline numeric
primitive. Its input is V(cathode) minus V(anode) within 0 to 12 V.
The charge gauge is zero at zero bias; the cathode and anode charges
have opposite signs. The incremental transfer is evaluated directly
with stable logarithm/exponential operations instead of subtracting
large nearly equal charges at each step. Integration starts from the
declared initial voltage, not necessarily zero charge. The primitive
does not solve terminal voltages or model DC current.

The case follows the bottom-wall reverse-depletion capacitance in the
[ngspice junction equations](https://nmg.gitlab.io/ngspice-manual/diodes/diodeequations/diodedc%2Ctransientandacmodelequations.html):
C0 times (1+reverse-bias/potential) raised to minus the grading exponent.
No sidewall term, diffusion storage, resistance, forward-bias
continuation, reverse breakdown, or temperature transformation is
qualified. The independently authored ngspice reference uses AREA=1,
CJO=330 pF, VJ=0.9 V, M=0.52, CJSW=0, TT=0, RS=0, IS=1e-30 A and
TEMP=TNOM=27 °C. FC is 0.5 and inactive throughout the strictly reverse
sweep. The reference integrates signed currents measured independently
at both terminals of the diode; the primitive never executes a deck.

The reference sweeps 0.25 → 2.75 → 0.25 V with a moving common-mode
voltage. In one local run with 26,045 timed points, the peak cathode
charge disagreement was 0.436 fC and the return-to-start residual was
0.407 fC. The two independently integrated terminal traces sum to
zero to numerical precision. At a 1.75 V reverse bias reached in both
directions, the nominal transfer from 0.25 V is 343.044 pC. Changing the
reference grading from 0.52 to 0.15 produces a 101.568 pC discrepancy at
that same bias. Authored reference deck SHA-256:
`3a7445ae79f149718e30e265f278e70134f80979a4200aed6986d6d85e0781b6`.

```sh
PYTHONPATH=tests:. python -m unittest test_junction_charge
```

This does not qualify a coupled MOS transient, a full device model or
a physical oscillator. No raw intake, product export, or audio path is
changed.
