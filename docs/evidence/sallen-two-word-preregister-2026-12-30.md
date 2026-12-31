# High-Q explicit two-word forms: prospective comparison

Base: 8184aceec61d42cff8d8b82dfd0715c646c1bcc3. The signed CLI is
unchanged. Scratch exploration found that two-word direct form can
recover the two q≈1 high-Q cases and their passive permutation,
while the two-word signed form can recover fast weak damping.
Neither was uniformly accurate on all scratch cases.

Restrict this study to Q>1, equivalently p^2<q. Preserve all prior
28 pairs in the denominator by explicitly identifying the excluded
non-high-Q pairs; the retained high-Q pairs include every previous
failed signed case. Freeze five prospective high-Q pairs in
`scripts/check_sallen_two_word.py`: three on either side of the
trace boundary and two fast weak-damping values. No fitted routing
rule: test both forms for every eligible pair separately, and retain
the count, failures and results for each. A per-case choice is not
a population qualification.

Split coefficients into a small exact dyadic coarse word
(2^-10 grid) and the remaining word. Explicit pair operations use
ordered TwoSum-style addition and a 4097 Dekker-style split to
recover some native product rounding; the remaining low-word
operations are not exact and this is not a proof under arbitrary
compiler optimizations, inputs or subnormal arithmetic. Retain the
old ordinary source guard and check the exact interval sum of both
emitted words against the direct or signed Jury inequalities.
Use the same independent Decimal convergence, long waveform,
candidate AC and native impulse/tail limits, actual native wrapper
and source identities as the preceding studies. No change to
thresholds, default or CLI behavior.

    python -m scripts.check_sallen_two_word
