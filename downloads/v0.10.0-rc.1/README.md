# Circuit2DSP 0.10.0-rc.1

This archived candidate covered local circuit factory evaluation. The original packaged assets are unavailable.

[Source at the RC.1 tag](https://github.com/mdmarinato/circuit-to-dsp/tree/v0.10.0-rc.1) · [Current packages and checksums](../README.md)

## What's new

- Audition recognized Schmitt oscillators as playable keyboard instruments and build the same generated voice locally as a monophonic MIDI CLAP.
- Compare dry and processed WAVs with the generated compressor, diode drive, and two-reservoir leveler. The original leveler also has local VST3 and CLAP builds.
- Start a local plugin build from the exact verified original circuit. A rejected, canceled, or obsolete upload does not discard the current generated preview or WAV.
- Import qualified native KiCad XML and passive KiCad SPICE exports; choose signal ports when the exact names are nonstandard. Raster and PCB images remain review-only unless corroborated. A visual candidate is not a verified netlist.
- Verify representations and audio with independent local reference checks. See the [factory coverage matrix](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.1/docs/factory-coverage.md).

## Try the preview

1. Check out the preserved `v0.10.0-rc.1` tag to follow these historical steps.
2. Run the application locally using the [build guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.1/docs/build.md). Try `fixtures/factory/schmitt-oscillator.cir` and `fixtures/factory/two-reservoir-leveler.cir`.
3. In the generated preview, use **Build a plugin locally**, then follow the [plugin guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.1/docs/plugins.md). No native plugin binaries are bundled.

[Installation](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.1/docs/install.md) · [Studio controls](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.10.0-rc.1/docs/controls.md)

Qualification covers the named profiles in software only. It does not imply
conversion of arbitrary photos, physical circuit equivalence, a commercial
compressor clone, or certified DAW compatibility.
