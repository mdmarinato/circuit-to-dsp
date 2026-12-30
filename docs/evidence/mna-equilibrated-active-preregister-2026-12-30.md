# Preregistered equilibrated algebraic solve

Base: d775a6459ec9dab36a2928deb6d946479c507676.

The frozen finite-inverting holdout was rejected by the existing
raw algebraic block condition bound. A one-pass power-of-two
row/column scaling scratch diagnostic found raw condition about
1.549e10, versus about 6.44 after scaling (units matter). This
does not itself prove the result.

Separate explicit equilibration solves R*A*D*z = R*rhs and recovers
x=D*z. Fix row and column powers of two from nearest log2 maximum
magnitudes, bounded to +/-40. Require positive finite maxima, finite
scaled matrix and RHS, scaled condition <= the existing 1e10 bound,
and componentwise backward residual in the unscaled original
equations <=64 binary64 eps, including zero-denominator handling.
A truly singular or near-singular normalized matrix, invalid
scaling or failed residual still refuses. The ordinary unscaled
path and every product profile remain unchanged.

Replay all six exact active fixtures with the independent reference,
all voltage and current probes, 8192-sample compiled JS/native
impulses and unchanged individual and conservation limits. Record
scaled/raw condition, exponents and backward residual; report any
native waveform/representability failure separately. In particular,
a recovered algebraic JS branch is not native or physical
qualification. No new automatic import or export profile.

    python -m scripts.check_mna_equilibrated_active
