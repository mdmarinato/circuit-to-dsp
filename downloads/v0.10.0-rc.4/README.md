# Circuit2DSP 0.10.0-rc.4

This candidate is for evaluating the circuit factory. It does not claim
general schematic-to-DSP conversion or 1:1 physical equivalence.

- Flat SPICE intake refuses explicit initial state, unsupported hierarchy
  and unresolved model dependencies. A refusal preserves the active circuit.
- Native KiCad inspection flags empty declared child sheets; LTspice ASC
  inspection exposes drawing metadata without binding external models.
- RC bench reports retain raw voltage residuals and show them relative to
  the fitted fundamental. These diagnostics do not score a physical capture.

Calibrated physical comparisons, conversion of an untouched external
synth and compressor, and broader DAW/platform qualification remain open.
The asymmetric diode prototype is experimental and is not a new product
model in this candidate.

[Build and verification](../../docs/build.md) ·
[Install and verify](../../docs/install.md) ·
[Studio controls](../../docs/controls.md) ·
[Deployment and rollback](../../docs/deployment.md#update-an-existing-vps)

The original RC.4 packages are unavailable. See the [source at the candidate documentation commit](https://github.com/mdmarinato/circuit-to-dsp/tree/cb85496dc244e81e81900cfe97236763f550cc11) or use the [current packages and checksums](../README.md).
