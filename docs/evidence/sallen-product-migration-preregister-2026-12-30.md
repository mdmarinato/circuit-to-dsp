# Preregistered numerical Sallen-Key migration qualification

[Roadmap](../roadmap.md) · [Observable recurrence](experimental-sallen-observable-2026-12-30.md)

Base: c8a967268002601c8afbaf9f9895ef30676d2c9b. This study does not
change the ordinary source. Freeze the cases and criteria before
measuring the alternate graph-derived recurrence.

Population: 18 value/order cases: the previous four named strata,
12 new strata (slow/high damping, slow/low damping, middle high/low
damping, asymmetric resistor swaps, fast high/low damping,
above-Nyquist corner, high-corner low Q, repeated pole, impedance
scaling), plus two reversed orders. Component literals and order
are fixed in `scripts/check_sallen_product_migration.py`. Retain all
cases in the results, including an existing checked-export refusal.
The original graph/input identity and ordinary product gate
determine eligibility, not the candidate's outcome. A tooling error
is not a guard. Three deliberate controls cover wrong feedback,
a measurable near-static impulse tail and target coefficient
rounding refusal; no destination may be created.

At 48 kHz, use 65,536 deterministic dyadic samples: opposite
step levels, alternating input, seeded noise/step, lower DC level
and 32,768 samples of silence. Compare against the direct
difference equation at 64- and 96-digit decimal precision, not
the alternate recurrence. Require convergence <=1e-14 V, JS
sample error <=1e-10 V and actual native C++ IEEE float32 waveform
error <=1e-7 V (no FMA contraction). Use the independently
measured candidate impulse length and unchanged existing ngspice
AC gate, then check native impulse error <=1e-7 V, final 256
samples <=1e-8 V, and original native-vs-ngspice tolerances.
Require sufficiently settled decimal and JS long tails <=1e-10 V
and native long tail <=1e-7 V. Measure actual context sizeof,
not assumed field counts, and record hashes. The standalone native
wrapper must compile both public entry points, agree sample-by-sample
between process and filter_sample, keep a separate silent channel
exactly silent, and restart identically after explicit reset. This is
not a DAW host validation. The original
waveform error is a comparison, not permission to relax limits.

The former 1e-10 V original-product equivalence gate for a
second MNA candidate remains a distinct gate and is not
redefined by this numerical migration study. No new export,
hardware, browser, DAW or release qualification is implied.
Unknown errors, any failed eligible candidate, any unguarded
control, or no eligible fixtures prevent a passing migration
study. Review broader default compatibility and cost before
contemplating a source change.

    python -m scripts.check_sallen_product_migration
