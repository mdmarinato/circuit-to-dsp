# Active receipt witness and binary32 round-trip

The [preregistered six-case study](mna-active-witness-preregister-2026-12-30.md)
retains the previous equilibrated solve, fixed limits, independent SPICE
and stimuli. The native harness emits ten significant decimal digits;
these round-trip to the original binary32 value. Reconstituting it
before comparison avoids treating text rounding as native arithmetic.

The status is unchanged: 52/52 JS and 44/52 native individual probes,
6/6 reference/JS conservation, 3/6 native conservation, 2/6 full
qualification. Eight native waveform gates fail; five of these
have nearest-binary32 floors exceeding the fixed physical-unit gate.

| Fixture | Probe | Native maximum | Nearest binary32 floor | Floor sample |
| --- | --- | ---: | ---: | ---: |
| Follower | raw node | 1.223e-5 V | 7.855e-7 V | 2 |
| Follower | Eraw | 1.591e-8 A/V | 8.574e-10 A/V | 2 |
| Inverter | raw node | 6.101e-6 V | 1.536e-6 V | 0 |
| Inverter | Eraw | 7.071e-9 A/V | 1.505e-9 A/V | 1 |
| Follower holdout | raw node | 2.159e-6 V | 3.835e-8 V | 0 |
| Follower holdout | Eraw | 2.560e-9 A/V | 1.099e-10 A/V | 0 |
| Inverter holdout | raw node | 1.089e-5 V | 2.555e-6 V | 0 |
| Inverter holdout | Eraw | 2.179e-8 A/V | 1.952e-9 A/V | 1 |

The expected unit impulse, fixture identity, generated source hash,
equilibration diagnostics, exact complex-point errors, KCL and
constitutive relations are independently reconciled in a static verifier.
The native and floor peak pairs share a JS waveform hash; their native
values must be representable, and the floor witness must use the nearest
binary32 value. Passing flags, tails and case denominators are checked.
A static witness does not authenticate a claimed trace or prove an
unobserved global peak. Optional remeasurement regenerates the six cases
and compares the complete report in the same toolchain environment.

    python -m scripts.check_mna_equilibrated_active > active.json
    # Previous command exits 1 because native qualification is incomplete.
    python -m scripts.verify_mna_active_receipt active.json
    python -m scripts.verify_mna_active_receipt active.json --remeasure
    python -m unittest discover -s tests -p test_mna_active_receipt.py -v

A valid receipt returns verified=true and status=incomplete. A missing
case, wrong source, altered current, threshold, flag, hash, nearest pair,
or inconsistent relation refuses. The five focused tests passed. This
does not change the automatic converter or its claims.
