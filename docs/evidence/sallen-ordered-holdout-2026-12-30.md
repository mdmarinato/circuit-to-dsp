# Prospective ordered Sallen-Key boundary holdout results

The [preregistered population](sallen-ordered-holdout-preregister-2026-12-30.md)
contains twelve new value/order pairs, separate from the prior
14-case study. The original converter gate is mandatory for every
attempt. Both explicit ordered research forms qualify all ten
eligible cases (20/20 eligible attempts); the two extreme circuits
refuse the original measurable-tail gate before either candidate,
four guarded attempts in the full 24-attempt denominator. No case
was silently dropped or counted as a pass.

| Case | Direct ordered | Signed ordered |
| --- | --- | --- |
| Near Q=1 slow | pass | pass |
| Near Q=1 mid | pass | pass |
| Near Q=1 fast | pass | pass |
| Signed transition q=0.995328 | pass | pass |
| Signed transition q=1.004544 | pass | pass |
| Asymmetric R ratio 47 | pass | pass |
| R ratio 47 swapped | pass | pass |
| Asymmetric R ratio 100 | pass | pass |
| R ratio 100 reversed order | pass | pass |
| Slow high Q | pass | pass |
| Extreme fast weak damping | original guarded | original guarded |
| Extreme slow corner (1Meg resistors) | original guarded | original guarded |

For the direct/signed eligible forms, the maxima of JS-vs-Decimal
error are 3.496e-13 / 3.239e-13 V, native long-waveform error
1.954e-8 / 2.013e-8 V and native impulse error 2.234e-8 /
2.234e-8 V, respectively. All 20 existing native wrapper checks
pass and measured filter contexts remain 24 bytes. The three
independent negative controls refuse without output. Together
with the previous research corpus this is 48/48 eligible
ordered attempts, plus four original guarded attempts. The
four guarded attempts do not imply a candidate measurement.

    python -m scripts.check_sallen_ordered_holdout
    python -m unittest discover -s tests -p test_sallen_ordered_holdout.py -v

Three focused tests passed (fixed denominator and identities,
signed transition sides, and real native gates on both sides).
The two extreme cases retain the original 65536-sample measurable
tail limit. No CLI, default or product scope change; physical and
DAW equivalence remains unverified.
