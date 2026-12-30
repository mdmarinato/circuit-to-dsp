# Complex-domain MNA graph conservation

[Preregistered criteria](mna-conservation-preregister-2026-12-30.md) · [Roadmap](../roadmap.md)

Base: 01ffa82ca1214cd475e7f177adb372775c3f969e.

The independent conservation study reproduced all twelve prior
eligible explicit CLI selections and checked each actual published
receipt: four R/C, five R/L/C and three native RLC candidate
selections. All twelve pass the fixed graph-derived Kirchhoff and
branch relations, using the preregistered reference criteria and
propagated existing point-error bounds. No limits changed.

    python -m scripts.check_mna_conservation_corpus

| Target | Node KCL count | Max residual A/V | Worst ratio to bound | Branch-relation count | Max residual V/V | Worst ratio to bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ngspice reference | 21 | 4.300e-11 | 0.195 | 21 | 6.400e-9 | 0.0288 |
| compiled JS probes | 21 | 2.657e-15 | 6.110e-5 | 21 | 4.028e-12 | 9.225e-5 |
| native float32 probes | 6 | 7.755e-10 | 0.0175 | 6 | 5.124e-7 | 0.0125 |

Ratios compare each frequency's residual to its own applicable
bound; the worst ratio and absolute maximum need not be from
the same point. KCL excludes IN and ground because the independent
ideal source's values are specified; it does not claim captured
external source current. Branch relations preserve orientation.

The two negative controls flip both reference and measured complex
points of a capacitor voltage or inductor current, keeping units,
source identity, point-error summaries and recorded pin orientation
unchanged. They still pass the prior receipt arithmetic consistency
check, but **fail** the independently derived branch/KCL relations.
This exposes a real distinction between per-probe comparisons and
coherence across the electrical graph.

    python -m unittest discover -s tests -p test_mna_conservation.py -v

Three tests exercise actual RC, RLC and native candidate records,
and both consistent-sign mutations. The study is separate offline
evidence at 48 kHz only; it does not claim actual product internal
probes, hardware, DAW, or authenticity. Given the complete frozen
outcomes, a subsequent opt-in receipt gate can require the
conservation report before publication, separately from the
unchanged per-probe and waveform checks. No automatic topology
or product source change is made here.

## Follow-up: gate opt-in publication and receipt verification

Base: 260ae6a7181d1bcf355a1b31f8fb374b23f54926. Require the
separate complex-kcl-v1 conservation report after the pointwise
receipt checks, before creating an explicitly requested MNA
bundle. The original product measurement, independent per-probe
and waveform gates are unchanged. This is an additional coherence
check, not a substitution for actual waveform validation.

The local receipt verifier re-derives the complete conservation
population and numerical metrics from the bound input graph and
frequency points, requiring matching saved results; it no longer
accepts the consistently sign-flipped witnesses even when their
per-probe errors reconcile. Optional remeasurement also requires
fresh conservation success. Legacy receipts lacking this extra
witness need regeneration for the current verifier.

Five focused conservation tests include both reversed-point
controls, forged summary and a real injected-current mutation
that previously passed pointwise gates but now blocks the opt-in
publication. The seven bundle-verifier tests remain applicable.
No default, topology or sample-rate change, hardware capture,
or claim of cryptographic authenticity.

The complete 51-selection MNA CLI replay after integration again
matched all expected outcomes (12 verified publications and 39
scope refusals), and all five conservation plus seven bundle
verifier tests passed.

## Reference precision regression in varied series RLC

Base: 18f54836e9be8b407984b78f13b9243c288ab85c. Re-exercising
the frozen 15 series RLC variants plus the weak-damping control
with the new conservation gate revealed one additional refusal:
damped_low-CRL (1 kohm, 220 mH, 470 nF), while 14 passed and the
control was correctly guarded. At node a, the ngspice reference
KCL residual was 6.106e-10 A/V (3.015 times the unchanged
reference limit); independent compiled JS and native residuals
still passed. This was not a reason to relax the gate.

The AC export had not specified ngspice's wrdata significant-digit
setting, which is global across invocations and may inherit
earlier settings. Explicitly set numdgt=16 for every AC run,
preserving topology, requested frequencies and all limits.
This reduces truncation in the actual independent solver values.
The reproduction's reference residual is now 1.987e-15 A/V
(worst ratio 5.876e-6); the complete checked candidate export
passes. Two focused regressions confirm both setting-independence
and that the previously refused value/order pair passes without
relaxation. The larger replay and suite are run separately; do not
infer their outcome from this one reproduction.
