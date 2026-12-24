# Circuit2DSP 0.10.0-rc.3

A consolidated prerelease for local evaluation. This does not replace
stable 0.9.1 or change the public Studio deployment.

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.3/circuit2dsp-0.10.0-rc.3.zip) ·
[tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.3/circuit2dsp-0.10.0-rc.3.tar.gz) ·
[SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.3/SHA256SUMS.txt) ·
[Standalone Monotron reference](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.3/poc-00.html)

## What changed

- Browse the existing circuit examples in the responsive Atlas. Unsuccessful
  imports leave the previous circuit in place.
- Convert the explicitly supported five-resistor inverting T-feedback
  topology. Other feedback networks are still inspected or refused when
  their format or electrical model is not supported.
- Review literal KiCad PDF fields against independent readers. This does
  not infer nets from a PDF or a photo.
- Use the opt-in loaded-RC bench scripts to read AC and step captures,
  correct a separate loopback measurement, and compare against a locked
  48 kHz model. Numerical controls are not physical measurements.
- Reproduce the mono leveler VST3 teardown diagnostics in a minimal Linux
  host. This is not a DAW certification and no native binaries are bundled.

Start with the [build guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.3/docs/build.md)
and the [local evidence index](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.3/docs/evidence/local-integration-2026-12-24.md).
Verify the archive against `SHA256SUMS.txt` before using it. Hardware
fidelity, broad photo conversion, and cross-platform DAW validation
remain outside this release's evidence.

[Install and verify](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.3/docs/install.md) ·
[Studio controls](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.3/docs/controls.md)
