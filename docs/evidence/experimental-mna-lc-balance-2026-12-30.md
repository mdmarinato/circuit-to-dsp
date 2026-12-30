# Balanced LC coordinates and mandatory non-impulse gate

[Roadmap](../roadmap.md) · [Non-impulse qualification](experimental-mna-series-variant-qualification-2026-12-30.md) · [Explicit candidate CLI](experimental-mna-series-candidate-cli-2026-12-30.md)

Base: 5ad07bd1d76b1885aaaa3437c77f91177cd6c978.

The initial frozen varied-circuit audit found two native/JS waveform
mismatches on non-impulse input despite passing the earlier impulse
gate. The separately opt-in three-component series RLC candidate now
uses a deterministic dimensional normalization of the two storage
coordinates. The capacitor voltage remains unchanged and the inductor
current is expressed as Z times current, where Z is the nearest
power of two to the ideal characteristic impedance sqrt(L/C).

This is a similarity transform A' = D A D^-1, B' = D B,
C' = C D^-1 with D = diag(1,Z). There is no parameter fit or
selection based on measured output. Physical current and voltage
observations are unchanged; the transformed matrix still passes the
coefficient and pole bounds and exact rounded-coefficient stability
guard. The original and default converter and its independent product
gate are unchanged. The candidate's native and JS implementations
now must also agree on the frozen non-impulse stimulus before
publication. Missing evidence or a failed waveform prevents export.
The receipt records scaling rule, impedance, stimulus hash, generated
native source identity and separate non-impulse comparisons.

The same 16 predeclared cases from the previous qualification were
re-run, without changing any values, input hashes, signal or limits.
All 15 candidate exports pass the ordinary, candidate, native impulse
and new non-impulse gates, and their independent post-export comparisons
pass. The weak-damping case remains rejected before publication.

| Previously failing order | Before balance native/JS peak (V) | After balance (V) |
| --- | ---: | ---: |
| Damped low RLC | 1.94e-7 | 6.68e-8 |
| Damped low LCR | 1.70e-7 | 4.90e-8 |

Across all 15 cases the maximum native non-impulse error is 6.68e-8 V
against the unchanged 1e-7 V criterion. Maximum JS/independent
reference error remains below 1.42e-12 V. The weak-damping guard
still returns the exact two-state pole/coefficient rejection.
All five new tests cover similarity preservation of poles and physical
observations, unchanged stimulus identity, actual receipt and source
binding, real formerly failing cases, and a current candidate whose
impulse passes but whose intentionally mutated native non-impulse
waveform prevents any output directory from being written.

    python -m scripts.check_mna_series_variants
    python -m unittest discover -s tests -p test_mna_lc_balance.py -v

The result qualifies these bounded input/parameter combinations
with an independent discrete reference and standalone compiled
native host. It does not establish arbitrary stimulus accuracy,
physical hardware, DAW, new Studio import modes, or release
qualification.
