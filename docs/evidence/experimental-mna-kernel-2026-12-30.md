# Bounded experimental one-state MNA kernel

[Roadmap](../roadmap.md) · [Controlled-source checkpoint](experimental-mna-controlled-2026-12-30.md) · [Reducer](../../circuit2vult/vultgen/linear_kernel.py) · [Regression](../../tests/test_experimental_mna_kernel.py)

Base: `06e7153ec3e99ccb6032fed364e78f406c07bd49`.

The previous prototype contained a placeholder state-space generator.
This checkpoint adds a **separate** explicitly invoked reducer for a
limited MNA system: one independent voltage input, one grounded
capacitor voltage state, a finite well-conditioned algebraic block
and positive effective damping. It does not invoke the old scaffold
or enable new automatic conversion.

Split the unknowns into the capacitor voltage `xd` and algebraic
voltages/branch currents `xa`. Solve the algebraic rows for
`xa = E*xd + F*u`, then substitute into the capacitor KCL. The resulting
scalar differential equation is discretized at 48 kHz with the
trapezoidal rule, retaining the previous input. Output probes may be
the capacitor voltage or an algebraic voltage reconstructed from
the updated state and current input.

Reject floating/dependent or multiple capacitor states, an additional
independent input, a directly voltage-constrained capacitor, nonfinite
coefficients, nonpositive damping, missing/non-ground output and
a pole magnitude of 0.9999 or greater. The coefficient bounds and
pole margin are conservative scope limitations, not a generalized
native-precision certificate.

## Authored controlled-source RC fixture

The differential transconductance input uses a 2 kΩ / 6 kΩ divider.
The ideal 0.8 mS source drives 12 kΩ in parallel with 47 nF. An ideal
gain-0.5 E element observes capacitor voltage minus input voltage with
an explicit 10 kΩ output load. Independent closed-form recurrence:

`cap[n] = ((1-alpha)*cap[n-1] + beta*(u[n]+u[n-1]))/(1+alpha)`

where `alpha=1/(2*48000*12000*47e-9)`,
`beta=0.0008/(4*2*48000*47e-9)` and `y[n]=(cap[n]-u[n])/2`.

The reducer yields pole 0.9637313216306396, drive
0.04352241404323227, observe 0.5 and direct -0.5. The impulse is
8,192 samples. Compiled Vult JavaScript (Node) and compiled native C++
(binary32, FMA disabled) are compared against the discrete reference
and complex ngspice AC response at the bilinear-mapped analog
frequencies for 20, 100, 500, 1000, 4000, 12000 and 20000 Hz.

| Check | Observed or enforced |
| --- | --- |
| JS vs independently derived sample recurrence | 1.51e-13 V peak |
| JS vs mapped ngspice complex response | 4.96e-10 V/V peak |
| Native C++ vs JS waveform | passed 1e-7 V absolute gate |
| Native C++ vs mapped ngspice | passed 2e-6 absolute + 1e-6 relative gate |
| Halving only the model transconductance | 0.598 V/V discrepancy |

All 11 experimental MNA tests passed, including three new reducer
and compiled-kernel tests. The Vult compiler is pinned at 0.4.15;
Node executed its JavaScript output, not a real Chromium tab. Run
`python -m unittest discover -s tests -p 'test_experimental*py' -v`.

This is an original small-signal R/C/G/E model, not a vendor device
model, complete compressor, physical transfer-function measurement,
or supported Studio upload. The follow-up should address two
independent grounded states, branch/probe preservation and broader
precision checks before adding any product profile.
