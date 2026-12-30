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
