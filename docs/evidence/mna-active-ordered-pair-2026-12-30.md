# Ordered pair internal active-state candidate

The [preregistered operation-boundary experiment](mna-active-ordered-pair-preregister-2026-12-30.md)
met its success criterion. Each binary operation in the compensated
transform now has its own intermediate. In the compiled follower
holdout C++, the old flattened expression is replaced, for example,
by these actual assignments:

    p0_e0 = (p0_ph + (- p0_prod));
    p0_e1 = (p0_e0 + p0_pl);
    p0_err = (p0_e3 + p0_ll);
    p0_e = (p0_ae + p0_be);

Five such generated-operation identities are checked in a real
compiler test. This supports the expression-order hypothesis, not
a general proof of arbitrary-input error-free arithmetic.

All 52/52 JS probes and 47/52 native probes passed under unchanged
limits, with no previous pass lost. All six cases now satisfy
independent reference, JS and native conservation; three of six
fully qualify. The initial two-word candidate had 44/52 native,
5/6 native conservation and 2/6 full qualification. The original
single-word baseline had 44/52, 3/6 and 2/6 respectively.

| Former native refusal | Baseline maximum | Ordered pair maximum | Outcome |
| --- | ---: | ---: | --- |
| Follower raw node | 1.223e-5 V | 7.853e-7 V | refuse |
| Follower Eraw | 1.591e-8 A/V | 8.576e-10 A/V | pass |
| Inverter raw node | 6.101e-6 V | 1.536e-6 V | refuse |
| Inverter Eraw | 7.071e-9 A/V | 1.505e-9 A/V | refuse |
| Follower holdout raw node | 2.159e-6 V | 3.836e-8 V | pass |
| Follower holdout Eraw | 2.560e-9 A/V | 1.099e-10 A/V | pass |
| Inverter holdout raw node | 1.089e-5 V | 2.555e-6 V | refuse |
| Inverter holdout Eraw | 2.179e-8 A/V | 1.952e-9 A/V | refuse |

For **all eight previously refused probes**, the measured maximum is
exactly the candidate's nearest binary32 output floor in the recorded
impulse. The three previously representable failures are recovered;
the remaining five exceed the unchanged absolute gate even at that
floor. The scalar native output format puts an unavoidable limit on
these exact waveform observations. Overall status remains incomplete.

Four focused tests passed, including the compiled operation boundary,
a recovered holdout and unrepresentable negative controls.

    python -m scripts.check_mna_active_two_word --ordered
    python -m unittest discover -s tests -p test_mna_active_ordered_pair.py -v

This is an experimental candidate only; the ordinary reduction,
previous pair source, automatic export gate and product remain
unchanged. Nonimpulse, arbitrary-duration, hardware, DAW and Studio
behavior are not established by these impulse results.
