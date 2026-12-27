# CD4049 numeric reference: drain–gate overlap sensitivity

This offline ablation changes **only CGDO** in both model cards of the
[exact pinned reference](xyce-4049-reference.md). Nominal, zero, and
double CGDO were declared before execution. No source, geometry,
other overlap term, junction, model series resistance, source value,
or integration setting is modified. The trusted fixture is accepted
only by its unchanged original source and gold-file digests; each
derived offline deck is identified by a separate digest. The
[receipt](evidence/xyce-4049-cgdo-2026-12-23.json) contains numeric
summaries only; no upstream deck or waveform is redistributed.

```sh
python scripts/check_xyce_4049_cgdo_ablation.py /path/to/local/4049-reference
```

The nominal UIC run passed the original cross-engine gates against the
published Xyce output, including 0.00150% relative frequency error.
For all cases the transient spans 500 µs, using Gear, and the rising
count, final complete-cycle metrics, and voltage extrema use V(8)
after 100 µs. Threshold crossings use 2.5 V.

| PMOS/NMOS CGDO (nF/m) | UIC rises | UIC frequency | UIC duty | OP |
| --- | ---: | ---: | ---: | --- |
| 182 / 130 (nominal) | 2 | 5076.467 Hz | 54.4893% | 0 rises, ~2.100025 V |
| 0 / 0 | 3 | 6233.084 Hz | 55.0851% | 0 rises, ~2.100025 V |
| 364 / 260 | 2 | 4401.337 Hz | 54.1902% | 0 rises, ~2.100025 V |

Dropping CGDO raised measured frequency by 22.8%; doubling it lowered
frequency by 13.3%. Although OP looks the same, the cold transient
and frequency do not. Make moving-gate/drain overlap charge a first
coupled-state requirement. Do not treat it as fixed shunt capacitance
or infer that other junction, series-resistance or overlap terms
are ignorable: this ablation does not measure their sensitivity or
establish interactions. These are modified numerical model results, not
hardware data, product imports, or a generated oscillator.
