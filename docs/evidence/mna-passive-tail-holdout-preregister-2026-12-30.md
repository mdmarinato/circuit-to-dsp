# Prospective modal-tail holdouts

Base: 8ef34ebb30fcc047d9ff3ab654975ee417ea923b.

Freeze a new passive population to challenge the diagnostic
introduced in the previous study. Reuse its exact independent
pole/residue algorithm, fixed stimulus, 16384 reference samples,
two fit samples, per-unit prediction allowance, pole separation
guards and terminal thresholds. Do not change the estimator
after observing the results. In particular, distinguish an
estimated window outside the finite capture from a verified
quiet window.

| RC fixture | R1 / R2 | C1 / C2 |
| --- | --- | --- |
| Grounded long | 47k / 100k | 220n / 100n |
| Floating asymmetric reverse | 100k / 2.2k | 220n / 4.7n |
| Mixed disparate | 100 / 220k | 4.7n / 100n |

Grounded, floating and mixed incidence is the existing ordered
RC fixture construction. Freeze five new series RLC fixtures,
all with the previous RLC order:

| RLC fixture | R | L | C |
| --- | ---: | ---: | ---: |
| Long weak damping | 0.47 | 0.1 H | 100 nF |
| Near critical from above | 200.000000001 | 10 mH | 1 uF |
| Near critical from below | 199.999999999 | 10 mH | 1 uF |
| Highly overdamped | 100k | 10 mH | 100 nF |
| Fast weak damping | 22 | 10 uH | 1 nF |

An additional RC estimator guard uses two identical independent
grounded RC branches driven from IN (10k and 47n on each,
outputs middle and out). Equal physical poles must refuse the
distinct-modal fit, without implying a converter refusal.
Retain the prior estimator's two other guards separately.

Measure the same five RC and three RLC observations, 30 in all.
Report any blocked independent reference or estimator, prediction
discrepancies and extrapolated windows without altering the
limits or excluding a failing case. The product's original
capture length, implementation accuracy gates and CLI scope
are unchanged. No hardware measurement is implied.
