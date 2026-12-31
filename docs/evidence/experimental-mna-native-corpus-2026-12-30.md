# Optional native float32 cross-audit of all bounded probes

[Roadmap](../roadmap.md) · [Frozen R/C corpus](experimental-mna-example-corpus-2026-12-30.md) · [Frozen inductive corpus](experimental-mna-rlc-corpus-2026-12-30.md)

Base: `c870990012c00a55793d14099ada1b5c693ef927`.

The offline audit commands now have a separate optional `--native`
mode. For every previously declared node, capacitor and inductor
probe, and for the exact checked product source, Vult 0.4.15 generates
C++ and a temporary standalone host executes the same finite impulse
with IEEE binary32 floats, C++17 and FMA contraction disabled. Receipts
retain generated source/header and harness digests and compiler
identity. Missing tools or incomplete/nonfinite/unsettled evidence
block rather than falling back to JavaScript. The JavaScript-only
default and opt-in product CLI publication gates are unchanged.

```sh
python -m scripts.check_mna_reduction --native examples/rc_high_pass.cir
python -m scripts.check_mna_reduction --rlc --native examples/series_rlc.cir
python -m scripts.check_mna_example_corpus --native
python -m scripts.check_mna_rlc_corpus --native
```

The added native gate requires complex response agreement with native
ngspice (2e-6 V/V absolute, 2e-8 A/V for currents, 1e-6 relative),
native/JS impulse waveform agreement at 1e-7 V or 1e-9 A/V and
native product/experimental output agreement at 1e-7 V. These are
the same conservative voltage tolerances used for the earlier
experimental C++ fixtures; they are a deliberately stricter
optional sample-level cross-check, not a physical acceptance
standard. No limits were relaxed after observing discrepancies.

Observed on Debian C++ 14.2.0, Vult 0.4.15:

| Corpus case | Native status | Product native/JS peak delta (V) | Native product/MNA peak delta (V) |
| --- | --- | ---: | ---: |
| Bridge RC | passed | 1.38e-8 | 6.99e-9 |
| Loaded RC | passed | 1.30e-9 | 0 |
| RC high-pass | passed | 1.40e-8 | 1.49e-8 |
| RC low-pass | passed | 1.58e-9 | 0 |
| Loaded RL | passed | 1.23e-8 | 1.49e-8 |
| Parallel resonator | passed | 2.04e-8 | 1.68e-8 |
| Series RLC band-pass | passed | 8.76e-8 | 9.32e-8 |
| Series RLC low-pass | **failed** | 1.22e-7 | 1.27e-7 |
| Series RLC high-pass | **failed** | 3.12e-7 | 2.99e-7 |

All 30 experimental internal/output/storage probes met the added
native gate, including five directly probed inductor currents
(maximum native/MNA current response error 4.74e-10 A/V against
ngspice). The existing product kernels for two RLC responses did
not meet the additional 1e-7 V sample-level criterion. Both
frequency-response errors remained small (maximum 1.79e-6 V/V),
and neither observation demonstrates instability. The RLC corpus
correctly returns nonzero/incomplete (3 passed, 2 failed, 12
out of scope); the R/C corpus returns 4 passed, 13 out of scope.
This result is compiler/target specific. Preserve the strict
gate and investigate the product realization before claiming
complete native equivalence.

Six focused controls include real native RC execution, a
current-only native mutation with valid JS, a product-only
native mutation, tool/stimulus failure, rejection of a JS-only
native receipt and the unchanged JS-only default.

```sh
python -m unittest discover -s tests -p test_mna_native_audit.py -v
```

This is standalone compiled-host and ideal simulator evidence, not a
real plugin host, DAW, browser, hardware or release qualification.
