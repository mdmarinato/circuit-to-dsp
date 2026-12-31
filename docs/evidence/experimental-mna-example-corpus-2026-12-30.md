# Frozen repository example audit

[Roadmap](../roadmap.md) · [Cross-audit command](experimental-mna-cross-audit-2026-12-30.md) · [Corpus manifest](../../tests/fixtures/mna_rc_example_corpus.json)

The offline MNA implementation audit is qualified here only over a
frozen population of the 17 text circuits in `examples/` at checkpoint
`234a302add5f016936a8378d142ce23701bacb9d`. The manifest records
each SHA-256, element-kind stratum, eligibility and expected probes.
A missing, additional, or changed source blocks the whole audit before
simulation. New topologies must be reviewed, not silently enrolled.

Reproduce from a configured checkout:

```bash
python -m scripts.check_mna_example_corpus
python -m unittest discover -s tests -p test_mna_example_corpus.py -v
```

The command reports a JSON receipt. All 4 eligible cases must pass and
all 13 out-of-scope cases must be rejected by the scope gate.
A failed or blocked eligible case is incomplete coverage, not an
exclusion. A missing expected probe or wrong input identity cannot pass.

| Eligible case | Probes | Peak absolute probe error vs ngspice (V/V) | Product/MNA impulse delta (V) |
| --- | ---: | ---: | ---: |
| Bridge RC | 4 | 7.29e-10 | 1.42e-13 |
| Loaded RC | 4 | 4.30e-10 | 0 |
| RC high-pass | 2 | 4.47e-10 | 5.00e-13 |
| RC low-pass | 2 | 4.47e-10 | 0 |

4/4 eligible cases and 12/12 declared internal/output/capacitor probes
passed at seven fixed mapped AC frequencies. The four product exports
also passed the existing CLI gate. The remaining 13 examples contain
diodes (6), inductors (5), an amplifier (1), or a variable resistor (1);
they are **out of scope**, not qualified or failed by this audit.

Four tests passed, including the real numeric corpus and three population,
drift and coverage regressions. Source digest, deletion and addition
controls block before any numerical audit. Reduced probe and blocked
eligible-case receipts cause an incomplete result.

This is not independent source-recognition or hardware coverage. The
same reviewed graph drives the product and ngspice references, and the
bounded audit checks compiled Node JavaScript only. No new import profile,
Studio route, release, or deployment is enabled.
