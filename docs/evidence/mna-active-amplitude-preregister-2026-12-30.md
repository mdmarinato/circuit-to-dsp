# Preregistered continuous amplitude strata for ordered active MNA

Base: 630423049c01f2f46268e8f3b2eec1d06c757614.

The ordered active scalar-output failures matched the nearest
binary32 floor for both the impulse and nonimpulse studies.
Test whether qualification remains stimulus-amplitude dependent
rather than treating successful lower-level tests as general coverage.

Use the same frozen six active networks and the exact preceding
4096-sample dyadic step/seeded noise/zero-tail sequence. Concatenate
three sections at gains 1/16, 1, and 4. This is one continuous
12288-sample input at 48 kHz, no context resets between sections;
each section includes the same zero tail. Use the unreduced full
MNA reference and ordered JS/native scalar output. Record all
52 observations per section (156), peak reference error, native
waveform discrepancy and nearest binary32 floor, terminal
samples and each section identity. Keep the identical JS reference
and native waveform/tail limits. The reference solver's existing
original-equation criterion remains unchanged.

Hypothesis: the low section is representable for all previously
floor-limited probes, while stronger sections may legitimately fail.
Each native failure must be reported separately as at/beyond the
representability floor or a remaining algorithmic difference. A
lower-amplitude success cannot authorize rescaling physical output or
change the product gate. No CLI, new topology, DAW or hardware claim.
