# Ordered active impulse and nonimpulse receipt reconciliation

The existing equilibrated impulse verifier now has an explicit
`--ordered` mode: reconstruct the ordered source for every observation,
check the fixed six-case population, source and native identities,
complex points, conservation, tail samples, native and nearest-float32
witnesses. It never silently retries or promotes an incomplete receipt.
The original mode accepts the prior equilibrated receipt unchanged.

The separate nonimpulse verifier reconstructs the full unreduced
reference trace, including its original-equation residual diagnostics,
for the same six cases and stimulus. It checks the exact reference
hashes and witness samples, both ordinary and ordered generated
source hashes, native identity, maximum absolute-error and
maximum normalized-error witnesses, both waveform hashes, scalar
float32 representability, terminal values, overlapping sample
consistency and all qualification flags. The normalized error witness
uses the fixed per-unit absolute and relative limits; the underlying
measurement still uses the original pointwise comparison and native
waveform limit. Both static verifiers reconcile compact evidence,
not authenticate a producer or prove unobserved waveform maxima.
An optional full remeasurement compares the entire regenerated
report, in the same toolchain/reference environment.

    python -m scripts.check_mna_active_two_word --ordered > ordered.json
    python -m scripts.verify_mna_active_receipt ordered.json --ordered --remeasure
    python -m scripts.check_mna_active_nonimpulse > nonimpulse.json
    python -m scripts.verify_mna_active_nonimpulse_receipt nonimpulse.json --remeasure

The two measurement commands retain their expected nonzero exit
because the native scalar-output evidence remains incomplete.
Both reports reconcile with identical full remeasurement:
ordered impulse 6/6 JS, 3/6 fully qualified; nonimpulse 52/52
ordinary + ordered JS, 49/52 native, 3/6 fully qualified.
Bad population, scope, source, reference, ratio, terminal, floor,
and qualification mutations fail closed. No product scope change.

    python -m unittest discover -s tests -p test_mna_active_ordered_receipt.py -v
    python -m unittest discover -s tests -p test_mna_active_nonimpulse_receipt.py -v
