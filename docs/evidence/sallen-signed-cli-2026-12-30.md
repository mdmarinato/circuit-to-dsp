# Explicit signed Sallen-Key numerical correction

[Build guide](../build.md) · [Roadmap](../roadmap.md) · [Signed study and failures](sallen-signed-migration-2026-12-30.md)

Base: 2f8d6136c3e0f36b815a70d4e0daf7fd1fbef5f1.

The 24/28 result does not qualify a general default migration.
Instead, this is an explicitly requested **per-input numerical
correction**, restricted to the already recognized ideal unity-gain
five-component Sallen-Key graph and a plain text input up to
64 KiB. The ordinary Sallen-Key and MNA profiles and Studio behavior
remain unchanged; no new import or sampling-rate coverage is claimed.

    python circuit2vult/circuit2vult.py examples/sallen_key.cir --signed-sallen-key --out build/sallen-precision

The option is mutually exclusive with MNA, WDF, finite op-amp and
attenuator options and cannot be used in staged extraction. It
requires the ordinary original gate before the candidate is even
considered. The original product source, netlist, sample rate,
measurement and input identity must match. The separately read
graph must match the checked graph, and Decimal reference values
are recovered from exact component literals and connectivity.

The selected compensated realization must then independently
pass the same ordinary AC gate, 64-/96-digit reference convergence,
65,536-frame JS and native float32 waveform limits, independent
native impulse and tails, and native process wrapper/reset
checks, with existing 48 kHz, 1e-10 V JS, 1e-7 V native and
ngspice proxy tolerances. Generated C++ and header hashes must match
across the wrapper and waveform probes. The new option measures
the disagreement with the original source but **does not claim
equivalence** to it: the purpose is expressly to correct that
source's numeric error against independent references. It does not
modify or invoke the separate MNA equivalence gate.

The existing transactional publication remains the only output
path. Missing or failed candidate evidence, a mismatched receipt,
or a changing destination publish neither a candidate nor a silent
fallback. A successful report records candidate and original source
hashes, original and candidate AC measurements, waveform metrics,
native target identity, stimulus hash, and standalone context sizes.

The real CLI regression replays all established 28 value/order
cases, including the four known failed high-Q cases. It requires both
the measured passing export identity and refusal without a directory.
The replay is deliberately not a new independent holdout study.

    python -m scripts.check_sallen_signed_cli_corpus
    python -m unittest discover -s tests -p test_sallen_signed_cli.py -v

The actual CLI replay passed: 24 published with matching receipts
and four refused without creating an output directory. The tests
also exercise near-static refusal, explicit scope exclusion, failed
original measurement, injected candidate failure/receipt mutation,
and preservation of a concurrently written destination. The
low-corner and above-Nyquist CLI fixtures demonstrate actual
correction and preserve the unmodified default artifact.

This is numerical and standalone native wrapper evidence only,
not a hardware, DAW, full browser or production release claim.
