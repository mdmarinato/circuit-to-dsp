# Why the ladder references differ at +0.22 V

The [earlier numerical holdout](diode-bias-incremental.md) found a
difference between the ideal Shockley tangent and ngspice's incremental
gain. Eleven separate DC operating points on a single reverse-biased
Schottky-model diode now isolate the model difference. No parameters or
voltage offsets were fitted.

The [upstream ngspice device implementation](https://github.com/ngspice/ngspice/blob/master/src/spicelib/devices/dio/dioload.c)
uses a reciprocal cubic correction in deep reverse bias instead of
continuing the same exponential. The piecewise prediction matches the
installed simulator's measured device current and conductance to
12.3 fA and 0.175 pS, respectively. Continuing the exponential across
the transition differs by up to 11.3 nS. The tested binary's SHA-256 was
`8b24e526865425243ee57efa9dcbdde99e7220393eb77a1ab863e849a2e0d761`.

At the original +0.22 V ladder bias, evaluate both laws at the same
native node voltages and change only the predicted branch conductances:

| Law used in the nodal Jacobian | Error versus ngspice gain (V/V) |
| --- | ---: |
| Exponential only | 9.136 × 10⁻⁶ |
| Piecewise native-style | 3.953 × 10⁻¹⁰ |

Across all nine ladder points, the piecewise prediction is within
1.234 × 10⁻⁶ V/V of ngspice. The two laws need not match to the tighter
bound in the prior report. This explains the discrepancy in the
numerical reference; it does not change Circuit2DSP's explicit ideal
Shockley law or assert which law matches a particular physical diode.
No runtime, audio, hardware, or external-design claim follows.

Repeat with `python -m scripts.check_diode_reverse_reference`.
