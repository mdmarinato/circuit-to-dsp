# Circuit2DSP 0.10.0-rc.2

This is a prerelease for evaluating the circuit factory locally, not a
replacement for the stable 0.9.1 release or an update to the public Studio.

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/circuit2dsp-0.10.0-rc.2.zip) · [tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/circuit2dsp-0.10.0-rc.2.tar.gz) · [SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/SHA256SUMS.txt) · [Standalone Monotron reference](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/poc-00.html)

## RC.2 changes

- Install KiCad 10 in hosted verification so the native schematic tests run without skipping the required exporter.
- Inspect a supported two-jack passive attenuator while preserving all twelve native contacts. Input direction and output load remain required before DSP generation.

## Factory preview

- Audition recognized Schmitt oscillators as playable keyboard instruments and build the same generated voice locally as a monophonic MIDI CLAP.
- Compare dry and processed WAVs with the generated compressor, diode drive, and two-reservoir leveler. The original leveler also has local VST3 and CLAP builds.
- Start a local plugin build from the exact verified original circuit. A rejected, canceled, or obsolete upload does not discard the current generated preview or WAV.
- Import qualified native KiCad XML and passive KiCad SPICE exports; choose signal ports when the exact names are nonstandard. Raster and PCB images remain review-only unless corroborated. A visual candidate is not a verified netlist.
- Verify representations and audio with independent local reference checks. See the [factory coverage matrix](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.2/docs/factory-coverage.md).

## Try the preview

1. Check the source archive against `SHA256SUMS.txt`.
2. Run the application locally using the [build guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.2/docs/build.md). Try `fixtures/factory/schmitt-oscillator.cir` and `fixtures/factory/two-reservoir-leveler.cir`.
3. In the generated preview, use **Build a plugin locally**, then follow the [plugin guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.2/docs/plugins.md). No native plugin binaries are bundled.

[Installation](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.2/docs/install.md) · [Studio controls](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.2/docs/controls.md)

Qualification covers the named profiles in software only. It does not imply
conversion of arbitrary photos, physical circuit equivalence, a commercial
compressor clone, or certified DAW compatibility.
