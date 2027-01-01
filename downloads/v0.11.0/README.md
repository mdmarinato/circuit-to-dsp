# Circuit2DSP 0.11.0

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/circuit2dsp-0.11.0.zip) ·
[tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/circuit2dsp-0.11.0.tar.gz) ·
[Standalone player](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/poc-00.html) ·
[SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/SHA256SUMS.txt)

Open the Studio circuit library to try the bundled examples. Microphone
and AUX input stay opt-in. Local conversion keeps designs on your machine.
Compare the download's SHA-256 with the corresponding entry before opening it.
[Install and verify](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.11.0/docs/install.md) ·
[Studio controls](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.11.0/docs/controls.md) ·
[Build and test](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.11.0/docs/build.md)

## Changes since 0.10.1

- Review the limits of 90 registered source cases. Eight have known scoped
  profiles, 21 require review, 60 remain blocked and one is planned.
- Try the scoped circuit pages or run additional checks on supported text
  netlists. The MNA and Sallen-Key precision profiles require explicit
  selection. The original comparison must still pass.
- Preserve pin identities, source conflicts and refusal reasons across
  native KiCad, SPICE and Markdown input. Use the complete-source option to
  require an independently verified graph for the exact original.
- Review new tests of compiled Vult, native numerical accuracy, host
  boundaries and conditional loads. The optional reference tooling uses
  PyMuPDF 1.26.7. Install the updated review pins before local verification.

## Results and limits

The BMC077 six-bit diagnostic matched all 384 forced ladder observations
and 1,536 loaded terminal observations. Six calibration targets remain
unreachable. Native single-float output misses 18 and 34 codes for the two
target steps at 100 nV. In the BMC076 logic diagnostic, both Vult hosts
agree with all 486 joint possibility masks. Actual logic thresholds,
assembly, output drive and physical agreement remain unresolved.
Neither module is available for whole-circuit export. The standalone
player is a behavioral reference. External schematics, firmware and
third-party tools referenced by the checks remain subject to their own terms.

[Tagged source](https://github.com/mdmarinato/circuit-to-dsp/tree/v0.11.0) ·
[Checks](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/release.yml) ·
[MIT license](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.11.0/LICENSE) ·
[Component licenses and credits](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.11.0/docs/licenses.md) ·
[Security](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.11.0/.github/SECURITY.md)
