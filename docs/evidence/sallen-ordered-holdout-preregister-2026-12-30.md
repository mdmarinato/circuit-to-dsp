# Prospective ordered Sallen-Key boundary holdouts

Frozen after the preceding 28/28 ordered research result and before
running these fixtures. The new cases are authored, not selected
from outcomes. Use 12 new value/order pairs, both ordered direct
and signed forms (24 attempts). Include near-Q=1 at slow and fast
corners, opposite sides of q=1, asymmetric resistance ratios and
extreme weak-damping/low-corner cases. Keep the original topology,
ordinary conversion eligibility and comparison limits unchanged.
Report original guard refusals separately from failed or passed
ordered attempts; neither a guard refusal nor a missing tool is
a candidate pass. No automatic CLI change or fallback.

| Name | R1 | R2 | C1 | C2 | order |
| --- | ---: | ---: | ---: | ---: | --- |
| q_near_one_slow | 100k | 100k | 47n | 10n | original |
| q_near_one_mid | 10k | 10k | 4.7n | 1n | original |
| q_near_one_fast | 1k | 1k | 4.7n | 1n | original |
| signed_transition_low | 10k | 10k | 10n | 108p | original |
| signed_transition_high | 10k | 10k | 10n | 109p | original |
| asymmetric_r47 | 1k | 47k | 100n | 1n | original |
| asymmetric_r47_swapped | 47k | 1k | 100n | 1n | original |
| asymmetric_r100 | 1k | 100k | 470n | 2.2n | original |
| asymmetric_r100_reversed | 1k | 100k | 470n | 2.2n | reversed |
| slow_high_q | 100k | 100k | 100n | 470p | original |
| extreme_fast_weak_damping | 1k | 1k | 100n | 1p | original |
| extreme_slow_corner | 1M | 1M | 100n | 1n | original |

All proposed cases are Q>1. The signed split variable
q=R1*R2*C1*C2*(2*48000)^2 crosses 1 between 108p and 109p.
Measure both forms independently with the existing 65536-sample
stimulus, Decimal independent reference, mapped ngspice and native
process-wrapper checks. This is a prospective research qualification
study, not proof of general coverage.
