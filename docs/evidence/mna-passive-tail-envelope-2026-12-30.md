# Independent passive modal tail estimates

The [preregistered study](mna-passive-tail-envelope-preregister-2026-12-30.md)
uses five previous RC and five series RLC cases. RC continuous
poles are calculated from an independently stamped two-node
physical conductance/capacitance model, and series RLC poles
from the physical characteristic quadratic. The original
trapezoidal map gives the two discrete poles. Only reference
samples 2048 and 2049 of each observation fit the two residues;
the rest of the 16384-sample independent full-MNA reference
checks the resulting modal estimate.

All 40 observations matched the finite reference predictions
and envelope within the preregistered numerical allowance.
The worst prediction discrepancy was 0.006859 of that allowance
and the maximum envelope excess was 0.000412 of its allowance.
The dependent RC and critically damped (repeated pole) series
RLC estimator guards both refused. Neither guard is a new
product scope decision.

The table shows the latest first modeled envelope-quiet
sample among the physical-unit probes of each fixture. The
two columns use the existing terminal thresholds independently.
The last observed above-limit reference samples are recorded
in the generated report.

| Fixture | 1e-10 | 1e-8 |
| --- | ---: | ---: |
| Grounded | 3906 | 3415 |
| Grounded asymmetric | 5539 | 4452 |
| Floating reverse | 2806 | 2599 |
| Mixed | 3584 | 3171 |
| Mixed reverse | 5285 | 4228 |
| Weakly damped RLC | 6842 | 5800 |
| Weakly damped LCR | 6842 | 5800 |
| Slow loaded RLC | 4477 | 3822 |
| Slow loaded LCR | 4492 | 3838 |
| Moderately underdamped RLC | 2532 | 2428 |

For example, the grounded-asymmetric last reference sample
above 1e-10 is index 5538 and the mixed-reverse one is 5284;
the earlier fixed 4096 samples cannot include either final
decay point. The complex weakly damped RLC envelope is
conservative in its observed finite capture: estimated first
quiet index 6842 versus last observed above-limit sample
6829. The envelope may overestimate because of mode
cancellation; it is not a necessary minimum duration.
The 20 reference hashes from the four common extended RC
cases match the independently generated checkpoint 84 evidence
exactly. All estimated sample indices are inside the observed
16384-sample reference.

    python -m scripts.check_mna_passive_tail_envelope
    python -m unittest discover -s tests -p test_mna_passive_tail_envelope.py -v

Four focused tests passed, including the analytical symmetric
RC poles, the repeated/dependent negative controls, an altered
late sample that the two initial fit samples cannot explain,
and the complete fixed study. A repeat produced the identical
report. The estimator is a diagnostic numerical approximation,
not an interval certificate, and does not extend the existing
capture limits. In particular, a reference-only quiet estimate
does not demonstrate native float32 accuracy, qualify an
original refusal or justify changing the product gate.
