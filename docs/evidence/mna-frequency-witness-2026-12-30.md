# MNA receipt complex-frequency witnesses and prepublication reconciliation

[Roadmap](../roadmap.md) · [R/C CLI receipt](experimental-mna-cli-receipt-2026-12-30.md) · [R/L/C CLI receipt](experimental-mna-rlc-cli-receipt-2026-12-30.md)

Base: 338bd169662dadf2565f330f25a41ce66ab7edb7.

The opt-in MNA receipts previously reported only peak complex error
and booleans. Relative tolerance is evaluated at each reference
amplitude; an aggregate peak alone cannot reconstruct this result.
The additive complex-pairs-v1 witness stores the ordered ngspice
reference and compiled JS real/imaginary values at the seven
existing bilinear-mapped frequencies. The native variant also
records actual float32 complex values. Units are explicitly V/V or
A/V; branch terminal orientation and exact generated probe-source
hashes are retained.

Before publishing an explicitly requested R/C or R/L/C audit or
series RLC candidate, independently re-derive the bounded input
graph, every required probe source, branch orientation, exact
product source, fixed frequency grid and existing limit values.
Reconcile the recorded pointwise complex comparisons and peak
summaries. Require the product reference to match the OUT probe,
and preserve both original sample-waveform limits and native
target identities. Missing/malformed or inconsistent evidence
blocks publication even if a stale pass flag is present. The
existing initial product measurement and MNA comparisons are
not replaced; no default or topology/rate change.

    python -m unittest discover -s tests -p test_mna_frequency_receipt.py -v

Real R/C and native series RLC receipts check every saved point
against the actual existing limits. Injected passing receipts with
mutated current-only points, wrong units, missing probes, incorrect
orientation or source identity are rejected without modifying
an empty destination. A native current-point mutation also blocks
a series RLC candidate. The witnesses are derived from simulation
and actual compiled software, not hardware or authentication.
Time-domain summary metrics still require remeasurement to
reproduce samples; a consistent receipt by itself cannot prove
prior execution or authenticity.
