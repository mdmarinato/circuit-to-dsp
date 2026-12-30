# Prospective series RLC mixed-unit boundaries

The [preregistered study](mna-ordered-series-holdout-preregister-2026-12-30.md)
retains ten new value/order cases and the original weak-damping guard.
All ten new cases are accepted by the original independent-storage
guard. The prior control refuses exactly as expected. Both balanced
realizations then execute all 30 mixed-unit observations on the
unchanged 4096-sample sequence.

| Case pair | Ordered result (RLC / LCR) | Limitation |
| --- | --- | --- |
| Moderately underdamped | pass / pass | none |
| Weakly damped | incomplete / incomplete | zero-tail still rings |
| Slow loaded | incomplete / incomplete | JS terminal fails |
| Ultrasonic | pass / pass | none |
| Near Nyquist | pass / pass | none |

Single-word and ordered JS each pass 20/30, while native
qualification improves from 16/30 to 24/30 with ordered arithmetic.
The eight recovered native observations include moderate capacitor
and output probes, the slow-loaded voltage probes and the ultrasonic
LCR output. Six of ten cases completely qualify. Four remain
incomplete, with all observations in the weakly damped cases failing
terminal checks and four slow-loaded voltage observations failing
the stricter JS terminal test. All of the ordered native waveform
maxima alone are within the fixed unit-specific bounds. Native
failure count is six, due to the weakly damped terminal values.
The independent reference agrees with the small-signal and
nonimpulse waveform within the original reference limits; it cannot
justify dropping the terminal gate.

    python -m scripts.check_mna_ordered_series_holdout
    python -m unittest discover -s tests -p test_mna_ordered_series_holdout.py -v

Two focused tests passed. The study itself intentionally exits 1
because candidate qualification is incomplete. The predeclared
denominator remains 10 prospective cases plus one guarded control;
no settings or output units changed and nothing was admitted to the
product CLI.
