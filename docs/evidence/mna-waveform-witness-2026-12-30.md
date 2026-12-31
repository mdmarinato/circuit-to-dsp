# Peak-pair waveform witnesses for MNA audit and series RLC candidate

[Roadmap](../roadmap.md) · [MNA verifier](mna-bundle-verifier-2026-12-30.md) · [Complex points](mna-frequency-witness-2026-12-30.md)

Base: c6ebd3389f9a7899a687a5e23a93aad430d7ccec.

The time-domain limits were previously represented by aggregate
peaks only. Each new receipt now binds the fixed unit-impulse
stimulus and the actual measured JS and native sample arrays by
SHA-256 of canonical little-endian binary64 samples. The
peak-pair-f64le-v1 witness retains sample count, first maximum
index, typed unit, paired recorded samples and both trace hashes.
It is compact rather than storing entire waveforms.

For native probes reconcile the reported peak against the retained
pair and check the JS/native trace digests; for the product compare
the exact OUT probe trace hashes in both targets. For the alternate
series candidate link the impulse JS trace to that same measured
product, and link the nonimpulse candidate JS digest across both
the original/candidate and native/JS witnesses. Enforce every
existing waveform bound without changing the original, candidate
or native gate thresholds. A mismatch blocks opt-in publication
or local verification. Older receipts without the waveform schema
require verified regeneration with the current checkout.

    python -m unittest discover -s tests -p test_mna_waveform_receipt.py -v

Four focused tests check canonical trace hashing, point arithmetic,
source-to-output/native/nonimpulse trace links, tampered trace
hashes or point/index/unit metadata, and a real injected nonimpulse
peak-pair failure. The frequency witnesses and receipt verifier
regression tests still pass. These are deterministic diagnostic
impulses and dyadic noise/step, not music samples.

A peak pair plus hashes cannot prove that the chosen index really
was the global maximum or that the hashes were honestly generated.
A forged pair with the same absolute difference is not detectable
from a digest without the underlying trace. The explicit
--remeasure option reruns the complete local comparisons; no
authentication, hardware, DAW, browser, or deployment claim.

The full frozen 51-selection CLI replay passed with 12 published
and 39 correctly refused, and the 4 peak, 3 frequency and 7
bundle-verifier tests passed (14 focused tests).
