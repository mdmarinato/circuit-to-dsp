# Symbolic reference for passive filters

[Validation](validation.md) · [Comparison script](../scripts/compare_symbolic.py) · [Tests](../tests/test_compare_symbolic.py)

[Lcapy](https://lcapy.readthedocs.io/en/latest/overview.html#transfer-functions) can derive the voltage transfer function H(s) = V(OUT)/V(IN) directly from an RLC graph. The expression helps check which output was modeled. For example, the three series RLC probes share the denominator `s**2 + 3000*s + 100000000`. The low-pass numerator is `100000000`, the band-pass numerator is `3000*s` and the high-pass numerator is `s**2`.

## Reproduce locally

Use the [development setup](build.md) with Node, the locked Vult compiler and libngspice. Install these optional packages in a local virtual environment. [Lcapy 1.24](https://pypi.org/project/lcapy/1.24/) imports the deprecated `pkg_resources` module supplied by the pinned setuptools version. The benchmark runs offline after setup. The hosted service and exported code have no Lcapy dependency.

```sh
python -m pip install lcapy==1.24 sympy==1.14.0 setuptools==80.9.0
mkdir -p build
python scripts/compare_symbolic.py > build/symbolic.json
python -m unittest discover -s tests -p test_compare_symbolic.py
```

The script reads nine fixed [example decks](../examples/), generates new identifiers and numbered nodes and converts normalized engineering values to exact SI fractions. Lcapy receives no original labels or simulator commands. SymPy reduces H(s) to a ratio of polynomials. Each case records `transfer_s`, input and implementation hashes, and separate gain and phase errors.

## Results

At 64 logarithmically spaced frequencies f from 20 Hz to 20 kHz, both comparisons passed for all nine decks with ngspice 44.2. Each column gives its largest absolute error across the nine examples. The limits were 0.001 dB and 0.01° using the principal angle of the complex response ratio.

| Measurement at OUT | Symbolic reference | Gain error | Phase error |
| --- | --- | ---: | ---: |
| ngspice, AC 1 at IN | H(j 2π f) | 4.21 × 10⁻⁸ dB | 9.75 × 10⁻⁸° |
| Compiled Vult, 8192-sample unit impulse from rest at 48 kHz | H(j 2 fₛ tan(π f / fₛ)) | 5.28 × 10⁻⁶ dB | 1.33 × 10⁻⁸° |

The [RC bridge](../examples/bridge_rc.cir) control increased C1 from 47 to 47.47 nF in compiled Vult alone. The unchanged symbolic target detected errors of 0.00182 dB and 0.0128°. The script exits nonzero for any missing measurement, out-of-tolerance baseline or missed mutation.

All three paths share the input graph. An incorrect connection or value in that graph could pass every comparison. The bilinear mapping accounts for frequency warping, so agreement at mapped frequencies does not establish agreement at nominal frequencies. This experiment covers fixed linear parts only. It measures neither schematic recognition nor hardware.

## Integration decisions

- **Graph input.** [SKiDL](https://github.com/devbisme/skidl/tree/efff5d71fe1297c48497266071b27043be476f06) can emit KiCad netlists. Use it to generate independent test graphs offline. Accept declarative exports only. Never execute a submitted Python design.
- **Generated code.** [SymPy CodeBlock.cse](https://docs.sympy.org/latest/modules/codegen.html#sympy.codegen.ast.CodeBlock.cse) can factor repeated expressions. First compare operation count, compiled impulse response and state update ordering on the RC bridge. Keep symbolic simplification outside the audio loop. [ToneStack](https://github.com/philipjcolangelo/tonestack/tree/105a832f0284912d93ebe23a833a1b8f01e5174a) illustrates offline coefficient generation for one pedal. It has no role in the verification path.
- **Device models.** [OpenVAF Reloaded](https://github.com/OpenVAF/OpenVAF-Reloaded/tree/f75e0cb64fb9a6bd01c325c253b6ef5b8ecd2d99) generates native OSDI libraries from Verilog-A. Test a pinned compiler, simulator ABI and redistributable model together on a trusted offline bench before expanding nonlinear coverage. Keep customer-supplied native code out of Studio.

Only Lcapy and SymPy ran in the symbolic experiment. The other candidates were reviewed from upstream documentation.
