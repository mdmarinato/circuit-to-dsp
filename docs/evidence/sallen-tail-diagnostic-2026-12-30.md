# Existing Sallen-Key tail refusals: numerical diagnosis

The [preregistered diagnostic](sallen-tail-diagnostic-preregister-2026-12-30.md)
measures the two extreme previously guarded cases and an eligible
slow-high-Q comparison. Actual ordinary JS reproduces both
65536-sample measurable-tail refusals. The independent Decimal
impulse confirms that they are real long-decay cases rather than
merely an artifact of the earlier compiler expression order.
The 1e-12 tail limit and 256-sample window are unchanged.

| Fixture | Independent tail at 65536 | Last above-limit index in 524288 reference | Envelope estimated window end |
| --- | ---: | ---: | ---: |
| Slow high Q (eligible control) | 2.397e-61 V | 11565 | 11846 |
| Extreme fast weak damping | 2.204e-7 V | 129423 | 129691 |
| Extreme slow corner | 1.694e-9 V | 102517 | 103275 |

The two Decimal precision runs agree exactly after conversion to
the binary64 reference array. The longer reference traces contain
a quiet window after the last observed above-limit sample, but a
finite capture and the analytic pole estimate are not an interval
certificate. The estimated windows are beyond the existing product
limit in both guarded cases.

Within the original 65536-sample capture, the ordered direct/signed
JS approximates the independent reference, and the measured native
versus JS errors for the extreme fast case are 1.939e-8 / 1.939e-8
V; for the extreme slow case they are 1.076e-8 / 1.751e-10 V.
Those waveform errors alone are not qualification: the independent
reference and ordered sources still have measurable tails above
1e-12. The original guard correctly refuses both.

    python -m scripts.check_sallen_tail_diagnostic
    python -m unittest discover -s tests -p test_sallen_tail_diagnostic.py -v

Three focused tests passed. The longer capture is reference-only,
not a native execution or product-gate extension. Existing CLI,
default and maximum capture length remain unchanged.
