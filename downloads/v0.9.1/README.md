# Circuit2DSP 0.9.1

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/circuit2dsp-0.9.1.zip) · [tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/circuit2dsp-0.9.1.tar.gz) · [Standalone Monotron reference](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/poc-00.html) · [SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/SHA256SUMS.txt)

## What's changed

- BMC011 Vult downloads now export the selected listening probe. LFO A/B/C and IN have their own compiler-compatible filenames; OUT keeps its original filename and nominal source.
- Saved Test history A/B comparisons stay ready while you change the live probe, waveform or pitch. Comparisons using the live stimulus still reset when it changes.
- Includes Studio and CLI reliability updates already integrated since 0.9.0.

## Verify and try

1. Check the downloaded files against SHA256SUMS.txt and follow [the installation guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.1/docs/install.md).
2. In the Studio library, open BMC011, select an LFO or IN listening probe, and choose **Export Vult**. Follow [the controls guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.1/docs/controls.md) and [the build guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.1/docs/build.md) for compilation and validation.

Browser and numerical checks do not establish physical audio or hardware equivalence. For private schematics, run the service locally.
