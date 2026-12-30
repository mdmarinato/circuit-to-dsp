# Explicit two-word high-Q correction: per-input CLI and receipt

[Build guide](../build.md) · [Two-word prospective study](sallen-two-word-2026-12-30.md) · [Receipt verification](sallen-signed-receipt-integrity-2026-12-30.md)

Base: d7c8f054e3d2a83dbda7bf78365c04fe1d54b9ad.

The earlier two-word study qualified only 6/14 direct and 7/14
signed high-Q cases. It does not justify migration or automatic
selection. Add an explicit opt-in which accepts precisely one
selected form. The old ordinary source and signed Sallen-Key,
MNA/RLC, Studio, finite op-amp and WDF behavior are unchanged.

    python circuit2vult/circuit2vult.py owned.cir --sallen-two-word direct --out build/precision-direct
    python circuit2vult/circuit2vult.py owned.cir --sallen-two-word signed --out build/precision-signed

Use an authored or otherwise authorized ideal unity-gain Sallen-Key
plain text netlist (64 KiB maximum). The widened numerical precision
study is not a wider recognized topology. The original graph and
ordinary stability/result must qualify first. The high-Q condition
is checked exactly on the source literals as
(r1+r2)^2*c2 < r1*r2*c1; equality Q=1 is excluded, as is Q<1.
The selected float-domain source guard and effective split-word
bounds are also required.

Each input runs the existing independent candidate gate: unchanged
ordinary AC comparison, exact-literal Decimal 64/96 agreement,
65,536-sample JS/native waveform limits, impulse/tail checks and
actual native process/reset/identity. No other candidate is tried
when the requested form fails. An unqualified or malformed receipt
cannot publish a directory. The receipt binds the selected form and
the graph-derived source, and is distinctly named sallen_two_word.
The original signed-sallen-key correction and its refusals remain
unchanged. This is numerical correction against an independent
reference, not an MNA original-equivalence claim.

    python -m scripts.verify_sallen_signed_receipt build/precision-direct --input owned.cir --two-word direct
    python -m scripts.verify_sallen_signed_receipt build/precision-signed --input owned.cir --two-word signed --remeasure

The verifier requires the caller's explicit form, refuses confused
signed-vs-two-word receipts and mismatched form metadata, checks the
same point/aggregate and native evidence, and optionally remeasures
only a freshly derived candidate. Integrity is not authenticity.

The replay exercises the 14 frozen high-Q cases through each CLI
form (28 selections), separately from the 19 previously excluded
non-high-Q graph/value pairs. Expected outcomes were frozen from
the prior independent numerical study: 6/14 direct, 7/14 signed;
all other selections must refuse without an artifact. The actual
CLI replay matched all 28 expectations: 13 published and 15 refused.
No fallback,
including the new fast weaker-damping falsifier.

    python -m scripts.check_sallen_two_word_cli_corpus
    python -m unittest discover -s tests -p test_sallen_two_word_cli.py -v

Six focused tests pass (exact scope, failed original, wrong form/source,
CLI stage, real direct/signed and verifier remeasurement, weak damping
refusal). The nine existing signed CLI and nine receipt tests also pass.

No general high-Q migration, multi-rate, hardware, DAW, browser
or performance qualification is claimed.
