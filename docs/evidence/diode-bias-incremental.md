# Incremental gain of an owned two-shunt diode ladder

Two grounded junctions with different polarities and an explicit load make
this a different test from the floating mixed-junction DC sweep. The expected
slope depends strongly on bias. At 0 V ngspice predicts about 0.809 V/V; at
the −0.9 V and +0.9 V endpoints it predicts about 0.0391 and 0.0565 V/V.

At nine fixed operating points, compare compiled Vult centered DC
perturbations (±100 µV and ±50 µV) with ngspice's small-signal linearization
from a separately authored deck. A third reference computes the tangent of
the independently solved ideal Shockley node equations. No media, parameter
fitting, sample-time alignment or transient solver is involved.

| Check | Measured maximum |
| --- | ---: |
| Vult versus ngspice incremental gain | 8.736 × 10⁻⁶ V/V |
| Vult versus exact ideal tangent | 1.627 × 10⁻⁶ V/V |
| Change when halving the DC perturbation | 1.742 × 10⁻⁶ V/V |
| Vult versus ngspice DC bias voltage | 1.296 µV |
| Worst discrepancy between the two references | 9.138 × 10⁻⁶ V/V |

The 2 × 10⁻⁶ V/V reference-agreement check failed at +0.22 V in the initial
experiment. Keep that discrepancy explicit: the final receipt separates
comparison to ngspice (2 × 10⁻⁵ V/V) from comparison to the exact ideal
tangent (2 × 10⁻⁶ V/V); it does not claim that the references agree to the
tighter limit or identify the source of their discrepancy. The wrong shunt
polarity, 10× input-to-output link resistance, and removed second shunt
each differed from ngspice by at least 0.438 V/V.

After installing the pinned compiler, run
`python -m scripts.check_diode_bias_incremental`. This qualifies only
this numerical static study, not a transient effect, commercial device,
external circuit, DAW or hardware.
