# Ordered two-capacitor RC study

The [preregistered six passive fixtures](mna-ordered-rc-preregister-2026-12-30.md)
span grounded, floating, reversed-orientation and mixed capacitor
ladders. Each retains five graph-derived observations, including
both capacitor drops and VIN current. All six independent
ngspice AC references and all-node conservation checks pass for
both the original and ordered impulse realizations. The dependent
parallel capacitor control refuses before an ordered candidate is
considered. The passive study's reference label explicitly
identifies a passive RC network, rather than a finite VCVS.

| Case | Ordinary impulse native | Ordered impulse native | Nonimpulse ordered JS/native |
| --- | ---: | ---: | ---: |
| Grounded | 5/5 | 5/5 | 5/5 + 5/5 |
| Grounded asymmetric | 3/5 | 5/5 | 1/5 + 3/5 |
| Floating | 5/5 | 5/5 | 5/5 + 5/5 |
| Floating reverse | 5/5 | 5/5 | 5/5 + 5/5 |
| Mixed | 5/5 | 5/5 | 5/5 + 5/5 |
| Mixed reverse | 5/5 | 5/5 | 1/5 + 1/5 |

All 30/30 ordinary and ordered JS impulse probes pass. Native
ordered impulse recovers both grounded asymmetric failures
(28/30 to 30/30), without losing a pass. At the separate
4096-sample step/noise/zero-tail input, 22/30 ordered JS and
24/30 ordered native qualify against the independent unreduced
MNA reference. Four of six cases fully qualify. All eight JS and
six native failures are terminal failures in two slow ladders,
not waveform discrepancies: the ordered reference maximum across
the affected probes remains below 4.1e-15 V and every native
waveform peak is below the fixed gate. In particular, the
grounded asymmetric output has terminal magnitude 4.515e-8 V
and the mixed reverse middle node 1.777e-8 V. No terminal limit
is relaxed.

    python -m scripts.check_mna_ordered_rc
    python -m unittest discover -s tests -p test_mna_ordered_rc.py -v

The measured study intentionally exits nonzero because the
nonimpulse status remains incomplete. Two focused tests passed.
No CLI, product scope, hardware or DAW behavior is implied.
