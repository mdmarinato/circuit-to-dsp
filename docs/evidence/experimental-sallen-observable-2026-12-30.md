# Independent observable-coordinate Sallen-Key recurrence

[Roadmap](../roadmap.md) · [Compensated MNA precision](experimental-mna-sallen-compensated-2026-12-30.md)

Base: f777a3f7cbaf959752eb4bb4f90dbd1ddfecb731.

The prior study isolated the remaining low-corner JS discrepancy in
the original direct-form decimal coefficients. A separate candidate
derived from the graph's analytic transfer (not the MNA solver)
tests whether the error can be avoided without increasing the
compiler's emitted 12 significant digits or changing tolerance.

For p=96000*linear, q=96000^2*quadratic and d=1+p+q, let
b=1/d, k=4/d, r=2*p/d. With v the previous output difference and
y the previous output, the exact recurrence is

    v' = v + b*(x + 2*x1 + x2) - k*y - r*v
    y' = y + v'

Compute the small coefficients directly instead of subtracting
near-unity rounded direct-form coefficients. Compensate both state
additions. Preserve the ordinary stability guard; the separate
effective transition has trace 2-k-r and determinant 1-r, so the
exact rounded coefficient enclosure requires k>0, 0<r<2,
4-k-2*r>0. This is a linear coefficient guard, not proof of
arbitrary-duration compensated floating-point behavior.

    python -m scripts.check_mna_sallen_observable

The same frozen five value/order cases, dyadic step/noise, strict
1e-10 V JS and 1e-7 V native limits, full original and independent
candidate measurement gates, C++17 float32 impulse/waveform, and
ngspice E1e9 proxy are retained. The candidate independently compares
against the compensated MNA model and analytic bilinear result.

| Case | JS vs analytic (V) | JS vs compensated MNA (V) | Native vs JS (V) | JS vs original product (V) |
| --- | ---: | ---: | ---: | ---: |
| Reference | 1.744e-13 | 2.193e-13 | 1.491e-8 | 1.370e-11 |
| Asymmetric | 2.259e-13 | 4.318e-13 | 1.525e-8 | 3.549e-11 |
| Low corner | 8.328e-14 | 1.970e-13 | 8.553e-9 | 7.075e-9 |
| High corner | 5.654e-13 | 5.328e-13 | 1.956e-8 | 5.614e-13 |
| Reference reversed | 1.744e-13 | 2.193e-13 | 1.491e-8 | 1.370e-11 |

All five separately satisfy the independent conditions; four satisfy
the unchanged original-product equivalence condition. The audit is
therefore **incomplete** (exit 1). The low-corner error is not silently
accepted. Neither the ordinary generated source nor a CLI or Studio
profile is changed. The alternative is a separate graph-based
experimental source function, not an export option.

Four regressions verify the actual default source remains distinct,
wrong feedback is refused, and the low/high/reversed experimental
results meet the intended separate criteria. A future migration
would require a separately validated ordinary-source correction
with compatibility and ordinary product gates, followed by full
candidate qualification. No hardware/DAW/Studio evidence.
