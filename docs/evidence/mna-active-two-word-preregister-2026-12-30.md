# Preregistered two-word active state experiment

Base: 17d2a951cdf2b5bb2fef54895c76144c9c7f9fe9.

The scalar binary32 output floor exceeds the existing limit in five of
eight refused active probes. Three others have representable targets
but native arithmetic discrepancy. Test a separate two-word internal
state and observation realization, returning the same single scalar
output. Do not change the output unit, format or gate.

Reuse the existing ordered pair arithmetic implementation. Normalize
each nonzero coefficient by an exact power of two via frexp, split the
mantissa on the existing dyadic grid, perform pair product, and
rescale both words. Apply the original coefficient/margin guards and
the interval Jury rectangle for reconstructed pair transition
coefficients. Each candidate is the same algebraic kernel and
trapezoidal recurrence, not a new topology or dynamic solver.

Replay all six frozen equilibrated fixtures, all 52 individual
observations, independent ngspice and conservation, both JS and native.
Record candidate physical waveform discrepancy and output floors;
compare against the previous single-word report. Predeclared success:
an improvement in one or more of the three previously representable
native refusals, with no new refusals among the 44 prior passes and no
JS or conservation regression. Never count a scalar output with an
excessive floor as passing. A partial result is a research finding,
not admission to the active CLI.
