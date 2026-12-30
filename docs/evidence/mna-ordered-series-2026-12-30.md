# Ordered two-word series RLC mixed-unit result

The [preregistered comparison](mna-ordered-series-preregister-2026-12-30.md)
keeps all fifteen previously frozen series value/order cases and the
weak-damping guard, using the same physically derived LC balance.
For each eligible case, actual compiled JS and native execute the
4096-sample step/noise/zero-tail sequence on OUT, the oriented capacitor
drop and the oriented inductor current. The independent reference is
the series impedance-division bilinear recurrence; current is the
resistor voltage divided by R with the original branch orientation.
This is a numerical reference check, not a new SPICE or hardware
qualification.

Both the single-word balanced realization and ordered pair balanced
realization passed **45/45 JS and 45/45 native observations**, and the
expected weak-damping case refused the original coefficient/pole
guard before either source ran. No previous pass was lost.

| Maximum over all applicable observations | Single-word balanced | Ordered pair |
| --- | ---: | ---: |
| JS voltage vs independent reference | 1.411e-12 V | 4.441e-15 V |
| JS current vs independent reference | 1.264e-15 A/V | 1.491e-18 A/V |
| Native voltage vs JS | 6.677e-8 V | 1.440e-8 V |
| Native current vs JS | 4.896e-11 A/V | 1.453e-11 A/V |

Under the unchanged voltage/current waveform limits, 44/45 ordered
native maxima equal their nearest-binary32 output floor (29/30
voltage and 15/15 current), versus 0/45 in the single-word comparison.
Thus the shared ordered arithmetic works on this mixed-storage
passive population, with improved measured precision even though
both realizations already pass the selected gates. The original
product equivalence, CLI, profile and export receipts remain unchanged.

    python -m scripts.check_mna_ordered_series
    python -m unittest discover -s tests -p test_mna_ordered_series.py -v

Two focused tests passed, including the real mixed-unit compiled
reference case and the original guard. The scope remains the frozen
population and stimulus, not arbitrary RLC or hardware fidelity.
