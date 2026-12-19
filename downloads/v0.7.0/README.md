# Circuit2DSP 0.7.0 · Archived

[Source at v0.7.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.7.0) · [Recorded checksums](SHA256SUMS.txt) · [Current downloads](https://github.com/mdmarinato/circuit2dsp/releases/latest)

## What changed

- [Play music](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/controls.md#play-music) adds bass, plucks, synchronized drums, original/circuit switching and two effect slots. Switch filters during a take. Use stereo, MIDI controllers, local mix presets and 44.1, 48 or 96 kHz WAV output.
- [Correct a drawing](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/recognition.md#edit-a-drawing) and check the reviewed netlist against compiled Vult. Read small reference/value pairs, additional handwritten units and printed terminal marks.
- Export ideal negative-feedback networks and red LED models. Explore [21 Monotron probes](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/references.md#monotron-scope) and 65 schematic values, including oscillator integration, rail drop and delay bandwidth estimates.
- Build [stereo plugins with an editor](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/plugins.md#stereo-and-editor).

## Verification and limits

Verification covers the same groove through both RC filters, stereo WAV export, MIDI and microphone simulations, a corrected network and an intentionally shorted pin. The [VST3 stereo check](https://github.com/mdmarinato/circuit2dsp/actions/runs/49710186616) rendered each channel separately on Linux, Windows and Intel macOS. Native binaries are built locally. Browser latency, arbitrary hardware, full device recognition and individual DAW behavior remain unverified.

For hosted AC export, install the ngspice shared library and the review dependencies. The [VPS procedure](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/deployment.md) prepares the Korg reference, checks a 0.5 V divider and restores the previous revision if a local check fails.

[Recognition evidence](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/recognition.md) · [Monotron model](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/references.md#monotron-scope) · [Roadmap](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/roadmap.md)
