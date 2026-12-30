# Alternating complementary Sallen-Key: held-out high-Q limit

[Roadmap](../roadmap.md) · [Preregistered signed study](sallen-signed-migration-preregister-2026-12-30.md) · [Previous migration study](sallen-product-migration-2026-12-30.md)

The alternating complementary source uses the q<1 pole-trace rule
and exact Jury guard described in the preregistration. It is a
separate graph-based source, not the ordinary or Studio export.

    python -m scripts.check_sallen_signed_migration

The full original population, candidate gates and native wrapper
are unchanged. **18/18** prior cases qualify. In particular, the
three earlier high-frequency failures now meet the strict 1e-7 V
waveform and impulse limits. The maximum native non-impulse error
in the prior population is 5.280e-8 V. Maximum JS disagreement with
the 64-/96-digit decimal reference is 7.657e-13 V.

| Previously failed case | Prior positive delta native vs JS (V) | Signed delta native vs JS (V) | Signed impulse native vs JS (V) |
| --- | ---: | ---: | ---: |
| Fast high Q | 1.851e-6 | 2.501e-8 | 2.361e-8 |
| Above Nyquist | 6.485e-6 | 5.060e-8 | 6.051e-8 |
| Above Nyquist reversed | 6.485e-6 | 5.060e-8 | 6.051e-8 |

However, the additional prospective value/order pairs clarify a
remaining problem:

| Held-out case | q | Selected recurrence | Native vs JS (V) | Status |
| --- | ---: | --- | ---: | --- |
| Boundary below | 0.977725 | complementary | 4.189e-8 | passed |
| Boundary above | 1.016064 | positive | 1.654e-8 | passed |
| Boundary high Q below | 0.967680 | complementary | 1.409e-7 | failed |
| Boundary high Q above | 1.013760 | positive | 1.266e-7 | failed |
| Fast weak damping | 0.009529 | complementary | 1.638e-7 | failed |
| Very fast overdamped | 0.000210 | complementary | 9.671e-8 | passed |
| Slow extra high Q | 21050.320896 | positive | 1.656e-8 | passed |
| Slow dominant | 9853.341696 | positive | 1.564e-8 | passed |
| Scaled high corner | 0.000092 | complementary | 5.060e-8 | passed |
| Boundary high Q below reversed | 0.967680 | complementary | 1.409e-7 | failed |

**6/10** prospective holdouts qualify, for 24/28 total.
Every original comparison passed; no failures were excluded.
All three existing controls still refuse without an output
directory; all standalone native wrapper checks pass. Both
recurrences still use 24-byte contexts on the tested target.
The four held-out failures are native long-waveform errors, not
JS errors or a reason to weaken the limit. The audit therefore
returns incomplete, exit 1. The default remains unchanged.

    python -m unittest discover -s tests -p test_sallen_signed_migration.py -v
    python -m unittest discover -s tests -p test_sallen_product_migration.py -v

Six signed regressions preserve population, mathematical selection,
the old stability refusal, the recovered above-Nyquist falsifier,
the boundary passes and one held-out high-Q failure. The previous
six study tests remain valid. Explore a balanced complex-pole
coordinate update for the strongly underdamped case, or a bounded
per-input opt-in numerical correction with every independent gate
intact. Do not present this study as general migration qualification.
