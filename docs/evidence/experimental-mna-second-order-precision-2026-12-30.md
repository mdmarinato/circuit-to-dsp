# Series RLC native precision attribution and alternate realization

[Roadmap](../roadmap.md) · [Native corpus](experimental-mna-native-corpus-2026-12-30.md) · [Inductor states](experimental-mna-inductor-states-2026-12-30.md)

Base: `2765b901b5484e15594cb6076933e00d2be7b6c6`.

The optional native corpus detected two existing product kernels
outside its 1e-7 V sample-level criterion. This diagnostic extracts
the **actual generated C++ literals and operation order** of the
three series RLC transposed direct-form realizations. It verifies
generated-source identity against the independently compiled host
and reconstructs the arithmetic with float32 coefficient rounding
alone (double operations), then with float32 rounding after each
operation. An unrecognized generated form or failure to reproduce
native samples within 1e-9 V blocks attribution. FMA contraction
is disabled.

The two contributions below are separately measured difference
sequences, not additive maxima (they may partly cancel).

| Series RLC output | Coefficient-only discrepancy (peak V) | Additional arithmetic discrepancy (peak V) | Actual native/JS peak V | Alternate MNA native/JS peak V |
| --- | ---: | ---: | ---: | ---: |
| Low-pass | 1.865e-7 | 1.187e-7 | 1.211e-7 | 2.303e-8 |
| Band-pass | 5.367e-8 | 4.483e-8 | 8.759e-8 | 7.650e-9 |
| High-pass | 1.771e-7 | 1.811e-7 | 3.115e-7 | 2.391e-8 |

The reconstructed arithmetic matches the actual C++ output to
better than 4.87e-11 V peak on this compiler. Both coefficient
quantization and arithmetic rounding contribute to the observed
difference; it is not evidence of instability or wrong input
connectivity.

A separate candidate uses the physically oriented capacitor
voltage and inductor current realization from the MNA solver.
Its JS impulse agrees with the ordinary product to better than
1.54e-11 V. Each of the three candidate sources passes the full
existing product comparison as well as the stricter native
waveform and mapped ngspice checks; maximum candidate native
frequency response error 2.43e-7 V/V. No test limits were lowered.
The results are reproducible on the current pinned Vult and C++
environment and do not replace or modify the default product
source.

```sh
python -m scripts.check_mna_second_order_precision
python -m unittest discover -s tests -p test_mna_second_order_precision.py -v
```

Two tests pass: the three actual candidate comparisons and
unrecognized generated arithmetic rejection. A later opt-in
candidate export should preserve the original product gate,
require both original and alternate validations and remain
separate from the default converter. This is ideal passive DSP
and native stand-alone host evidence, not hardware or DAW.
