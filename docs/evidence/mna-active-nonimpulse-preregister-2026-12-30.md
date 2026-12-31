# Preregistered nonimpulse active verification

Base: aa40250f798af5253a7cc3c26e14c6791fd1f2ff.

Use the same fixed six active cases and the existing 4096-sample
dyadic step/seeded noise/zero-tail sequence from the passive study,
at 48000 Hz. Compare actual compiled ordered-pair JS and native to
an unreduced full MNA trapezoidal reference and to the ordinary
single-word compiled JS. The full reference uses the original stamped
matrix, no coordinate elimination, row/column maximum equilibration
and an original-equation componentwise backward residual bound of
64 binary64 eps. This is an independent numerical reduction check
on the identical graph, not an independent SPICE transient.

Individual waveform JS vs full reference and ordinary JS vs full
reference use the existing absolute/relative per-unit audit limits
(2e-8 V, 2e-10 A, 1e-7 relative); the native-vs-ordered-JS
waveform bound is unchanged (1e-7 V, 1e-9 A). Retain actual native
sample quantization, exact floor witnesses and terminal bounds
(JS 1e-10, native 1e-8). Record counts, failures, scalar floors,
input and generated source/trace identities. No changes to the
product gate or wider physical fidelity claim.
