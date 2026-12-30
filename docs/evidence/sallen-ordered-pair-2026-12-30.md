# Ordered two-word Sallen-Key: all frozen attempts qualified

The [preregistered comparison](sallen-ordered-pair-preregister-2026-12-30.md)
reuses the separate binary-operation boundary implementation from the
[active MNA study](mna-active-ordered-pair-2026-12-30.md). The direct
and signed Sallen-Key equations, coefficient splitting, stability
enclosures, ordinary eligibility, 65536-sample stimulus, Decimal
reference, mapped ngspice points, native ABI wrapper and all limits
remain unchanged. Only the explicitly selected pair arithmetic
implementation differs.

Both ordered forms qualified **14/14** cases each, i.e. **28/28**
attempts. This recovers all 15 former refusals (direct 6/14 and
signed 7/14) without losing any previously passing attempt. The
nine retained high-Q value/order pairs and five prospective holdouts
remain fixed. The 19 earlier cases outside the high-Q stratum
remain excluded, not counted as passes. The wrong-feedback,
near-static and float32 rounding-boundary controls each refuse
without an output destination.

| Criterion (maximum across 14) | Direct ordered | Signed ordered | Existing limit |
| --- | ---: | ---: | ---: |
| JS vs Decimal reference | 1.341e-12 V | 7.447e-13 V | 1e-10 V |
| Native nonimpulse vs JS | 2.589e-8 V | 2.144e-8 V | 1e-7 V |
| Native impulse vs JS | 2.566e-8 V | 2.566e-8 V | 1e-7 V |
| Native vs mapped ngspice | 5.744e-7 V/V | 5.470e-7 V/V | original pointwise absolute/relative gate |
| Native filter context | 24 bytes | 24 bytes | measured wrapper |

The previously failed low corner and slow underdamped cases recover
in both forms. The generated C++ retains the explicit residual
intermediates exercised in the regression test. Before/after hashes
for all 28 previous Sallen source forms and six representative
ordered MNA sources are identical. This is a separate research
candidate; the existing selected two-word CLI still uses the
original source and receipt verifier. No automatic fallback,
release, export profile expansion or hardware equivalence is implied.

    python -m scripts.check_sallen_two_word --ordered
    python -m unittest discover -s tests -p test_sallen_ordered_pair.py -v

Four focused tests passed, including exact original source identities,
negative topology/stratum guards, generated C++ boundaries, and real
low-corner recovery through all unchanged software gates. Qualification
is limited to the frozen population and measured stimuli.
