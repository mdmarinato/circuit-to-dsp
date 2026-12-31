# Frozen diagnostic of the original measurable-tail guard

Base: 32ca9580d195ea84e65407433133d2529d5888c7.

The prospective ordered study refused two extreme high-Q networks
because the original Vult impulse still had a measurable tail at
65536 samples. Freeze those two named networks and the eligible
slow_high_q case as comparison, not a new prospective qualification
population. Investigate the source of the refusal without widening
the original gate.

At the existing maximum length, compare the original compiled JS
and both ordered compiled JS/native forms against the independent
Decimal reference; report the maximum absolute response error
and 256-sample terminal-window peaks at the unchanged 1e-12
tail criterion. Reproduce the ordinary gate explicitly. A separate
reference-only diagnostic computes a 524288-sample Decimal
impulse and an analytic distinct complex-conjugate pole envelope,
including a prospective estimate of the index at which that
envelope falls below 1e-12. Use two Decimal precisions for the
reference. The finite long trace and decimal envelope estimate
are not a rigorous interval certificate or grounds to extend the
product capture limit. No native capture beyond 65536, no automatic
export, no default/CLI changes.
