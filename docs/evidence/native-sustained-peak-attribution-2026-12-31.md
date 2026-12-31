# Sustained exact-bit peak attribution

The [preregistered attribution](native-sustained-peak-attribution-preregister-2026-12-31.md)
reproduces all seven observation/stimulus rows and ten distinct
scalar modes, including actual output binary32 values E,
pre-output binary64 D, candidate C, stable S and original J
hashes, independent precision and partition/fresh/reset controls.
All coherent gates and all prior absolute refusals are unchanged.

| High narrow at amplitude 0.8 | Max E−S (V/V) | Max E−D (V/V) | Max D−S (V/V) | Samples with abs(E−S) > 1e-7 |
| --- | ---: | ---: | ---: | ---: |
| C baseline | 1.139744e-7 | 1.143388e-7 | 1.494263e-8 | 28 |
| C Nyq1 | 1.122653e-7 | 1.143388e-7 | 1.494263e-8 | 4 |
| L baseline | 1.151540e-7 | 1.158588e-7 | 1.542531e-8 | 55 |

Before the final output quantizer, both refused lanes are well
inside the absolute and coherent allowances. Signed time-domain
closure is exactly zero in all ten rows. At sample 1458 on L,
the emitted code 3f838921 gives E−D = +1.1585875e-7 and D−S =
−7.04774e-10 V/V. The adjacent code 3f838920 is much closer
to both references at that sample. For C Nyq1 the analogous
worst sample is 389 (3f83f282 versus nearest 3f83f281).

All 96,000 scalar samples across the ten captures admit at
least one binary32 code within **both** C/S absolute budgets.
The largest necessary joint error on the refusing C and L
stimuli is 5.926244e-8 and 5.954581e-8 respectively. Thus there
is no pointwise binary32 representability impossibility in this
observed population. It does not prove a causal real-time
quantization strategy satisfying all spectral gates.

Counterfactual nearest-D rounding reduces C and L maximum
stable-reference errors to 6.735694e-8 and 6.569616e-8 V/V.
The C coherent gate also passes, but L nearest-D coherence
refuses (0.07330665 dB / 0.3721103 degrees against S), as do
nearest-S, nearest-C and joint-midpoint projections for L.
The actual baseline L still passes coherent frequency. Therefore
unconditional nearest rounding would trade the observed absolute
refusal for a relative-frequency refusal. All counterfactuals are
diagnostic only. A bounded causal feedback experiment must
retain the absolute and coherent limits, preserve prior controls,
and avoid unbounded residual state. No output mode is admitted.

Two complete actual reports are byte-identical (166633 bytes),
SHA256 `967269b832dce903ec6e610e01050f6d188adcc05dc55e9a195e0caa9ecbd166`.
Thirteen focused tests pass. Reproduce:

```sh
python -m scripts.check_native_sustained_peak_attribution \
  --plan /path/to/exact-149-plan.json --prior /path/to/exact-152-report.json
```
