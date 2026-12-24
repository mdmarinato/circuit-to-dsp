# Explicit resistor T-feedback model

This narrow extension to the existing ideal-opamp graph solver supports an
inverting amplifier whose five fixed resistors provide exactly these roles:

- IN to the inverting summing node.
- OUT to the T junction and the T junction to the inverting input.
- The T junction to return.
- OUT to return, the explicit load.

Use one `O` primitive, with the noninverting input at return. OUT, return,
IN, the summing node and the junction must be distinct. This alternative
does not accept extra parts, parallel branches, reactive arms, other opamp
models, or arbitrary resistive paths. It retains the original electrical
nodes and branches; it does not replace them with a collapsed resistance.
The existing direct-feedback admission is unchanged.

```sh
python -m circuit2vult.circuit2vult fixtures/owned-opamp/t-feedback/positive.cir \
  --opamp 80000 280000 --out build/t-feedback-owned
```

The optional CLI settings declare an 80,000 V/V open-loop gain and 280 kHz
gain-bandwidth. The report records those values, a 3.5 Hz pole and the
exact input hash. Plain text HTTP conversion uses the existing **ideal**
model, not those finite settings. Both paths use the explicit 68 kΩ load.
The [frozen selection and limits](../fixtures/owned-opamp/t-feedback/freeze.json)
record the earlier refusal and the wrong polarity, unsupported symbol and
missing shunt controls. Those negatives must produce no CLI bundle or HTTP
Vult download; a separate graph review may still show structural
information.

This is an owned small-signal model, not knowledge of a physical opamp or
qualification of arbitrary active circuits. No output resistance, rails,
swing limit, slew, saturation, noise, or hardware performance is modeled.

## Gate 5 qualification

The frozen circuit failed at baseline `760d99a440bf8e3fd200e1604ff47645ce9d039e`:
the CLI returned exit 1 without a bundle and both text HTTP converter
mounts returned 422 without a Vult download. The freeze commit
`fa11896b7837c67d5549aabc8e9e50d9dff6dbf3` predates the product change.
No fixture or threshold was changed to make the comparison pass.

On integrated implementation and test commit
`cda0d4c42b6c2263fb8029386d0db78199d65023`, the original circuit yielded
both an ideal export and an explicitly finite export. A separately written
ngspice reference and KCL calculation used the same declared input, output,
return and 68 kΩ load. The test compiled the exported Vult to JavaScript and
compared responses at 64 bilinear-mapped frequencies from 20 Hz to 20 kHz
at 48 kHz:

| Comparison | Maximum gain error | Maximum phase error |
| --- | ---: | ---: |
| Exported ideal model vs. independent ngspice | 0 dB at reported precision | 0° |
| Exported finite model vs. independent ngspice | 3.70 × 10⁻⁸ dB | 7.53 × 10⁻⁸° |
| Wrong shunt attachment vs. the frozen expectation | 2.02 dB | 2.21° |

The preregistered limits were 0.001 dB and 0.01°. Both HTTP mounts delivered
the same ideal Vult source; compiling each produced the same kernel as the
ideal CLI reference check. The wrong polarity, unsupported primitive and
missing shunt all refused export in the CLI and both HTTP mounts. For the
parseable refusals, the server returned a diagnostic for inspection. With
that response (or an HTTP 422 for an unsupported primitive), the production
Studio import function preserved the previous circuit in a Node control-flow
test with simulated transport and UI. The positive control entered the
ordinary load and export path. This was not a real-browser rerun.

To repeat the checks with the [local build dependencies](build.md):

```sh
export PATH="$PWD/node_modules/.bin:$PATH"
python -m scripts.check_t_feedback_holdout fixtures/owned-opamp/t-feedback/positive.cir
PYTHONPATH="$PWD:$PWD/tests" python -m unittest -v \
  test_t_feedback_product test_t_feedback_oracle test_finite_opamp \
  test_native_finite_opamp test_kicad_import test_http_kicad
node --test tests/test_t_feedback_studio.cjs
```

These checks passed 36 Python and six Node tests. The numerical receipt
SHA-256 in the tested environment was
`2517ecc85470b51fb1b2c82aeb354ccca1b8d96e4f206a550c3adc4a6bc79117`.
This verifies Gate 5 locally for this one family. It does not qualify
native plugin code, a DAW render, hardware, arbitrary feedback networks,
the full CI suite, or a new public preview.

### Supplemental native-float comparison

Run `python -m scripts.check_t_feedback_native` with the pinned Vult
0.4.15, libngspice and a local C++ compiler. This compiles the exact
ideal and finite exports to native C++ float; it does not build a plugin.
It observes 8,192 numerical impulse-response values in each process
and compares their frequency response to the same independent ngspice
reference and unchanged limits at all 64 mapped points.

With GCC 14.2.0 on Linux, `-O0` and `-O2` with floating-point contraction
and fast math disabled produced identical values for each mode. The ideal
maximum error was 2.43 × 10⁻⁸ dB and 0°. The finite maximum error was
5.13 × 10⁻⁷ dB and 1.32 × 10⁻⁶°. For the finite negative control,
resetting state at every sample instead of retaining it missed by 1.17 dB
and 28.18°. No recording, DAW, plugin format, other sample rate, Chromium
run or physical amplifier was tested. This result does not change the
MVP score or promote the preview.
