# Ordered Sallen-Key research report verifier

The ordered Sallen-Key research reports now have a separate
explicit profile verifier. Select either the original frozen
14-case ordered comparison or the new prospective 12-case
holdout comparison. It reconstructs the exact authored input,
both graph-derived source hashes, high-Q scope, requested
form, fixed case/order denominator, stimulus hash, existing AC
measurement points/limits and impulse tail, numerical summary
limits, native compiler/wrapper identities and context size.
The per-attempt native proxy maximum in these reports is also
below the existing absolute 2e-6 V/V limit. The verifier
conservatively refuses a report needing the relative allowance
without additional evidence. It rechecks a claimed original
measurable-tail refusal on the freshly generated ordinary source,
once per distinct input; a fabricated guard or missing case is
not a pass.

    python -m scripts.check_sallen_two_word --ordered > frozen.json
    python -m scripts.verify_sallen_ordered_study frozen.json --profile frozen --remeasure
    python -m scripts.check_sallen_ordered_holdout > prospective.json
    python -m scripts.verify_sallen_ordered_study prospective.json --profile prospective --remeasure

The static check reconciles compact evidence, not authorship or
full unobserved waveforms. The optional replay regenerates all
cases and compares the entire reports using the same pinned
toolchain. The distinct product bundle verifier and existing
CLI sources are unchanged. Four focused tests cover missing
population, controls, source/form/AC/native mutations and a real
versus fabricated original guard.

    python -m unittest discover -s tests -p test_sallen_ordered_study_receipt.py -v
