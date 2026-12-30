# Active full-sample discrete graph conservation

The [preregistered active temporal study](mna-active-time-conservation-preregister-2026-12-30.md)
uses the six original active fixtures, 52 ordered observations
and the fixed 4096-sample input. It extends the explicitly
selected offline relation check to the finite controlled voltage
source and ideal amplifier constraints, without changing the
existing passive mode. All non-ground node KCL uses paired
trapezoidal branch current, including oriented independent and
controlled voltage branch currents. The E source's instantaneous
differential gain relation and ideal O input-voltage equality
are independent of the reduced state coordinates.

| Fixture | Reference / JS / native conservation | JS / native individual waveforms | Controls |
| --- | --- | --- | --- |
| Ideal Sallen-Key | pass / pass / pass | 7/7 + 7/7 | 4/4 |
| Reversed ideal | pass / pass / pass | 7/7 + 7/7 | 4/4 |
| Finite follower | pass / pass / pass | 9/9 + 8/9 | 4/4 |
| Finite inverter | pass / pass / pass | 10/10 + 9/10 | 4/4 |
| Follower holdout | pass / pass / pass | 9/9 + 9/9 | 4/4 |
| Inverter holdout | pass / pass / pass | 10/10 + 9/10 | 4/4 |

All six reference, JS and native circuit graphs pass all
time-domain relations at the unchanged propagated unit budgets.
The maximum native normalized KCL residual is 0.279844 of its
allowance, and the maximum native constitutive residual is
0.033826 of its allowance. All 24 negative controls are
detected, including the six specific controlled-source
constitutive relation mutations.

All 52 source/compiled identities, complete reference and native
waveform witnesses, flags and terminal values match their
previous checkpoint 45 nonimpulse records. The individual
native scalar result remains 49/52 (three raw internal voltage
refusals) and only three of six cases fully qualify. Temporal
graph coherence is not a substitute for those individual gates.

The optional offline trace file contains the actual observations
in the specified case and sorted-probe order, 52 x 3 x 4096
little-endian binary64 samples, 5,111,808 bytes. The full report
stores the file identity. Neither generated artifact is
committed. The new mode is a research study, not a CLI export
profile or a physical measurement.

    python -m scripts.check_mna_active_time_conservation --trace-file active.f64le > active.json
    PYTHONPATH=tests:. python -m unittest test_mna_active_time_conservation test_mna_time_conservation test_mna_time_conservation_receipt -v

The study intentionally exits nonzero due to the three original
scalar refusals. Ten regression tests passed, including the
new explicit active mode guard, actual finite-inverting graph,
and existing passive relations and trace receipt tests.
