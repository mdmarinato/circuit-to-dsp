# Experimental scoped Adder export

Checkpoint 299 introduces an explicit opt-in local export for the six-input/two-output Len Popp Precision Adder signal diagnostic. This is **not** a default Studio profile, plugin or complete physical circuit.

The three exact previously verified source/load impedance boundaries are accepted at ±12 or diagnostic ±15 V only, with all six jacks plugged. The 48 kHz host uses 8× internal computation and 64-sample latency. The original full schematic/board, shared rails, indicator circuitry and manufacturer parser refusals remain explicitly separate. No source artwork or vendor model is redistributed.

```sh
python scripts/export_scoped_adder.py --rail 12 --boundary 470 5600 100000 --out build/adder-reference
```

The command requires the exact source fit, stable loaded-port fit and causal-host receipt hashes; validates every one of 48 basis/frequency observations against all four absolute/wire-relative observed criteria, then regenerates the Vult and C++ host. Generated code, harness and compiler identity must match the recorded exact witness. It creates a new complete bundle (Vult, generated C++/headers, compiled local host, support header, README, manifest with file SHA-256), refuses unsupported parameters, altered evidence, compiler mismatch and existing destinations. The host's six numeric voltage columns are independent inputs; stdout has two output voltages. The scalar Vult fallback is not the full six-input route. Only fixed small-signal scope is qualified; arbitrary levels and real-time/plugin portability are unverified.

Actual exported local host: all six basis inputs route to their corresponding bus, opposite bus exact zero, repeated captures identical, wire delay exactly 64 samples. Existing destination and forced compile failure refuse without publishing partial bundle. This makes the exact previously verified signal host usable as a **scoped reference**, without increasing full-device or physical certification counts.

Source: [Len Popp's pinned Adder project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Adder), CC BY 4.0, and [source audit](len-adder-source-audit.md). The [boundary host receipt](../database/source-revision-audits/len-adder-boundary-host-224.json) remains the quantitative reference.
