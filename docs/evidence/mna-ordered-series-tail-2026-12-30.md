# RLC nonimpulse terminal diagnostic

The [preregistered follow-up](mna-ordered-series-tail-preregister-2026-12-30.md)
keeps the four new RLC cases that did not qualify the original
4096-sample study. Append zeros, without changing the previous
stimulus, to 16384 samples. Reuse both compiled balanced sources,
the independent unmodified series reference and identical
physical-unit waveform and terminal limits.

The independent reference confirms the original weakly damped
capacitor terminal is 1.328e-5 V and inductor current terminal
magnitude is 4.134e-8 A/V. The slow-loaded capacitor terminal
magnitude is 1.463e-9 V, above the JS 1e-10 terminal bound.
The longer zero tail brings these values below 1e-28 in the
weakly damped cases and below 1e-46 in the slow-loaded cases.

All twelve ordered JS and native observations meet the same
reference/waveform and terminal limits on the longer diagnostic.
Both orders of both value strata pass. Single-word JS also
passes 12/12, but single-word native only 3/12, separating the
remaining arithmetic discrepancy from finite capture duration.
The original shorter study remains incomplete; this is not a
change of its fixed stimulus, any product gate or any profile.

    python -m scripts.check_mna_ordered_series_tail
    python -m unittest discover -s tests -p test_mna_ordered_series_tail.py -v

Two focused tests passed, including exact original prefix,
appended silence and original refusal versus longer diagnostic
through actual compiled targets. No claim of arbitrary-duration
or hardware behavior.
