# Preregistered passive RC terminal diagnostic

Base: f3a5d842fcbf953afe65a70f3e2dd1e4f62be4d6.

The unchanged [six-case ordered RC study](mna-ordered-rc-2026-12-30.md)
had 22/30 ordered JS and 24/30 native nonimpulse passes. The
two incomplete cases were grounded_asym and mixed_reverse;
every native waveform discrepancy was below its fixed limit,
but the original finite terminal capture was not. Freeze those
two cases and the grounded and mixed complete controls (four
cases, five physical-unit probes per case). Do not adjust any
component value or capacitor orientation.

For each case run the original 4096-sample dyadic step/seeded
noise input and an independent 16384-sample diagnostic made by
appending only zeros. Retain the exact original impulse and
nonimpulse source-generation path, including the original raw
independent-storage guard and explicit equilibration for the
ordered candidate.

Compare the unreduced trapezoidal full-MNA reference, compiled
ordinary JavaScript, compiled ordered JavaScript and actual
native ordered C++ with binary32 output. For every probe,
compare the first 4096 samples of each long trace byte-for-byte
with the corresponding original trace hash, and reconcile the
original/extended source and compiled identities. Record the
reference terminal at each boundary, waveform witnesses, and
the original and extended terminal decisions separately.

The existing native, absolute/relative JS, and terminal limits
are unchanged. The extended trace is diagnostic only; the
original incomplete 4096-sample result remains incomplete
even if its longer diagnostic qualifies. A prefix, source,
reference-residual or identity mismatch blocks the diagnostic.
Do not add a new product or CLI profile, change the default
solver, or claim physical equivalence.
