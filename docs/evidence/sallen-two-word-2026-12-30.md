# Two-word high-Q experiments: partial recovery, not a new export

[Roadmap](../roadmap.md) · [Preregistration](sallen-two-word-preregister-2026-12-30.md) · [Signed CLI](sallen-signed-cli-2026-12-30.md)

The direct and signed two-word state sources implement the explicit
split-coefficient operations and rounded effective-coefficient
guards described in the preregistration. Both preserve the ordinary
product's original target stability guard and restrict this
experimental comparison to Q>1. The actual ordinary and signed
CLI sources are unchanged.

    python -m scripts.check_sallen_two_word

The 28 earlier value/order pairs are partitioned: nine are high Q,
19 are outside this specific experimental stratum, including no
previous signed failures. The nine retained cases and five new
prospective high-Q cases each run both independent forms. All
14 cases are eligible under the original ordinary gate. The prior
three negative controls remain guarded. The direct form qualifies
**6/14**, the signed two-word form **7/14**, so neither qualifies
as a generally better realization (exit 1).

| Case | Direct two-word native vs JS (V) | Signed two-word native vs JS (V) | Direct / signed |
| --- | ---: | ---: | --- |
| Low corner | 6.172e-5 | 7.062e-7 | fail / fail |
| Slow underdamped | 2.060e-4 | 4.511e-7 | fail / fail |
| Mid high Q | 1.299e-6 | 3.875e-8 | fail / pass |
| Fast high Q | 6.094e-7 | 4.112e-8 | fail / pass |
| Boundary high Q below | 4.401e-8 | 1.542e-7 | pass / fail |
| Boundary high Q above | 4.373e-8 | 1.082e-7 | pass / fail |
| Fast weak damping | 1.613e-6 | 9.121e-8 | fail / pass |
| Slow extra high Q | 1.045e-4 | 2.977e-7 | fail / fail |
| Boundary high Q below reversed | 4.401e-8 | 1.542e-7 | pass / fail |
| Holdout high Q trace positive | 4.045e-8 | 5.812e-8 | pass / pass |
| Holdout high Q trace negative | 5.638e-8 | 9.447e-8 | pass / pass |
| Holdout high Q trace positive farther | 3.595e-8 | 6.156e-8 | pass / pass |
| Holdout fast weaker damping | 3.768e-6 | 1.246e-7 | fail / fail |
| Holdout fast damped comparison | 1.906e-6 | 7.514e-8 | fail / pass |

Each of the four signed CLI falsifiers now has **one** separately
qualifying two-word variant (three value/order pairs in the direct
form; fast weak damping in the signed form). They are not silently
substituted for the signed CLI source: the forms are explicit
experiments. Previous successful low-corner/slow candidates can
be much worse when using the two-word form, and the fresh weaker
damping case fails both. These results disprove a universal
advantage of the pair arithmetic. They motivate a future bounded,
explicit per-input multi-realization study with recorded attempts
and no relaxation of independent limits. No case was dropped after
measurement.

    python -m unittest discover -s tests -p test_sallen_two_word.py -v

Four regressions check interval enclosures, the retained/excluded
denominator, the strict scope, and actual separate native passes
for the boundary and fast weak-damping cases. The candidate context
is still 24 bytes on the tested standalone target, but the
generated arithmetic is larger; no DAW/cost/performance or
physical claims are made.
