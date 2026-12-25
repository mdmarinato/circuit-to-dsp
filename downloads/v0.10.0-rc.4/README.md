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

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.4/circuit2dsp-0.10.0-rc.4.zip) ·
[tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.4/circuit2dsp-0.10.0-rc.4.tar.gz) ·
[SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.4/SHA256SUMS.txt) ·
[Standalone Monotron reference](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.4/poc-00.html)
