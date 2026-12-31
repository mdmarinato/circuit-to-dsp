# Signed observable recurrence: prospective qualification

[Roadmap](../roadmap.md) · [Previous migration falsifiers](sallen-product-migration-2026-12-30.md)

Base: ac9bf98ef6b25b77fc332d0ba3dd00767b4f65a5.

The positive-delta state update around +1 is well conditioned for
slow poles but failed the unchanged native bounds for fast high-Q
and above-Nyquist corners. The mathematical pole-trace sign is
a deterministic selection rule: if q>=1 retain the existing
positive-delta candidate; if q<1 (negative trace), use the
alternating complementary recurrence. The threshold is not fitted
to waveform errors. No change to the ordinary product.

For the latter, E=H-1 has numerator
-p*(1-z^-2)-q*(1-z^-1)^2 divided by d. Let e=y-x and
w=e[n]+e[n-1]. With F the normalized E numerator applied
to the last three inputs:

    w' = -w + (F + (4q/d)*e + (2p/d)*w)
    e' = -e + w'
    y' = x + e'

The compensated addition residual must be **added**, rather than
subtracted, when the prior state changes sign. The effective
transition trace is k+r-2, determinant 1-r, with k=4q/d,
r=2p/d; exact Jury bounds require k>0, 0<r<2, and
4-k-2r>0. Retain the existing direct-form target guard.

A scratch exploratory check of the previously failed cases suggests
the complementary variant may reduce float32 drift; that is not
held-out evidence. Freeze ten new value/order pairs before running
this study, including both sides of the q=1 boundary, high-Q
boundary values, fast weak damping, faster overdamping, slow
high-Q, strongly separated slow time constants, impedance scaling
and a reversed boundary case. The exact literals are in
`scripts/check_sallen_signed_migration.py`. Preserve and report
the 18 older cases separately, including all known failures and the
same three negative controls.

Inherit the entire previous protocol unchanged: 65,536-sample
dyadic long stimulus, Decimal 64/96 cross-check, ordinary product
original eligibility, candidate's ordinary AC gate, native
unit impulse and long waveforms, tails, standalone C++ process
wrapper/reset and context sizes, same limits. Missing, blocked or
failed eligible rows must not disappear from the denominator.
No default migration if either population has an eligible failure
or an unclassified row. No hardware/DAW/browser claims.

    python -m scripts.check_sallen_signed_migration
