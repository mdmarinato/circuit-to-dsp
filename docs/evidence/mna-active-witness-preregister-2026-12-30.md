# Preregistered active observation witness replay

Base: 3b6fa274f3ec55995cc2458574df2465be094f0e.

Replay the fixed six equilibrated active fixtures with identical
stimulus, seven frequencies, independent ngspice, and all original
limits. Native host output is printed with ten significant digits
(sufficient to round-trip IEEE binary32). Recover the actual binary32
samples before comparison; distinguish decimal text rounding from
physical output quantization. No change to the native host, generator,
or product profile.

For each observation record the nearest-binary32 peak pair, native
peak pair and shared JS trace hash, terminal samples and input identity.
A static verifier will reconstruct fixture identities and the source
hash, independently reconcile complex point errors, KCL, constitutive
relations, witness arithmetic, binary32 representability, pass flags
and the full fixed denominator. Invalid or missing receipts refuse;
consistent incomplete evidence remains incomplete, not qualified.
Peak witnesses alone cannot establish the global maximum or authenticate
the traces; optional remeasurement compares the entire newly produced
report with the submitted report. Do not lower any threshold.
