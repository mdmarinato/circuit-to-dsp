# Preregistered passive RC/RLC modal tail estimates

Base: 798048a094383aeb52353ef7e30def8870de7db7.

The existing longer RC and RLC diagnostics showed finite
capture-duration refusals. Investigate whether independent
pole/residue estimates can explain the required zero-tail
window, without changing any product capture or numerical gate.

Freeze five existing passive RC networks (grounded, grounded_asym,
floating_reverse, mixed, mixed_reverse) and five series RLC
networks (weakly_damped and slow_loaded, each RLC and LCR order,
plus moderately_underdamped RLC). Retain the original seeded
4096-sample nonimpulse stimulus and append zeros to 16384,
as in the existing tail diagnostics. Use all five prior RC
observations and the three previous series RLC observations
(OUT, capacitor drop, inductor current). The dependent parallel
capacitor control and a new authored critically damped series
RLC case (R=200 ohm, L=10 mH, C=1 uF) must remain outside the
distinct-pole modal estimator; the latter is an estimator guard,
not a product-scope refusal.

For RC, independently stamp the two internal grounded-input
conductance and capacitance matrices directly from the
resistor/capacitor incidence and derive their continuous poles.
For series RLC, derive the continuous poles independently from
the physical R/L/C characteristic quadratic. Map to discrete
poles through the original 48000 Hz trapezoidal substitution.
Reject nonfinite, non-decaying, dependent and near-repeated
poles rather than fitting an ill-conditioned modal pair.

Use only the independent unreduced trapezoidal MNA reference at
the first two zero-input tail samples (2048 and 2049) to solve
the two modal coefficients for each observation. Evaluate the
monotone model envelope from the two pole magnitudes and residue
magnitudes. Validate its predicted trace and envelope against the
remaining independent 16384-sample reference: finite prediction
difference at most 1e-12 V/V or 1e-14 A/V plus 1e-8 times the
reference magnitude. This is a diagnostic numerical check, not
an interval certificate. The modeled envelope must not fall
below a measured sample beyond that numerical allowance.
When reporting a last-above sample, compare the estimate using
the same allowance to avoid treating floating-point crossover
roundoff as proof of a tail bound.

Report the first predicted envelope-quiet sample for the
unchanged 1e-10 and 1e-8 terminal thresholds, and the reference's
last observed above-threshold index within the finite capture.
Estimates outside the measured window are explicitly unverified.
The estimates concern the reference only, not scalar-native
accuracy or arbitrary-duration behavior. Do not change any
capture gate, threshold, product path, export or hardware claim.
