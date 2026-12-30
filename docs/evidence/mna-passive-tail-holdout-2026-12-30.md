# Prospective passive modal tail holdouts

The [preregistered additional population](mna-passive-tail-holdout-preregister-2026-12-30.md)
tests the unchanged estimator against three new RC and five
series RLC fixtures. Differing pole magnitudes, both sides of
critical damping, and high frequency are retained rather than
selected after viewing results.

| Fixture | Measured result | Latest predicted 1e-10 quiet index |
| --- | --- | ---: |
| Grounded long | 5/5 observations | 20072 |
| Floating asymmetric reverse | 5/5 | 22206 |
| Mixed disparate | 5/5 | 19317 |
| Long weak damping RLC | original model guard | unavailable |
| Near critical above RLC | 3/3 | 2203 |
| Near critical below RLC | 3/3 | 2203 |
| Highly overdamped RLC | 3/3 | 10552 |
| Fast weak damping RLC | 3/3 | 10854 |

The seven measured circuits agree with the prediction within
the existing diagnostic numerical allowance (27/27 observed
probes, 30 originally intended). The worst normalized modal
prediction residual is 0.015230 of its allowance, in the
near-critical-above case. The repeated-RC estimator guard
also refuses exactly as preregistered.

Fourteen threshold estimates lie beyond the 16384-sample
reference, all in the three long RC networks. Every one
still has a measured sample above its threshold at index
16383. These estimates are extrapolations, not observed quiet
windows or interval certificates. In particular the floating
asymmetric reverse network predicts 22206 for 1e-10 and
17239 for 1e-8. The independent reference capture is insufficient
to confirm either estimate after its predicted crossing.

The long weak damping RLC fixture triggers the unchanged
two-state coefficient/pole guard during the existing checked
MNA reference construction. It is reported blocked rather
than omitted, fit with a different model, or promoted.
The overall intended population remains incomplete.

    python -m scripts.check_mna_passive_tail_holdout
    python -m unittest discover -s tests -p test_mna_passive_tail_holdout.py -v

The diagnostic intentionally exits nonzero for the blocked
case. Two focused tests confirm the fixed population, repeated
pole control and explicit unverified extrapolations. No
estimator constants, original product gates, scalar precision
criteria or supported topology are changed.
