# Circuit2DSP 0.6.0 · Archived

[Source at v0.6.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.6.0) · [Recorded checksums](SHA256SUMS.txt) · [Current downloads](https://github.com/mdmarinato/circuit2dsp/releases/latest)

1. Open **Play music** on a filter. Try the bass sequence, a local file, audio interface, computer keyboard or MIDI input. Record a mono 48 kHz WAV. A validated AC review can open directly in this panel.
2. [Build Linux VST3, CLAP or LADSPA plugins](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/plugins.md) from trusted Vult exports. The build checks process audio through VST3, CLAP and LADSPA. Full host compatibility remains unverified.
3. Inspect rotated resistor bodies, rectangular IC contacts and crossing wires. Review handwritten suggestions, including engineering notation and thin bridges between digits. A contact location alone cannot establish IC pin numbering.
4. Simulate a diode network with capacitors, try the generic germanium model or vary the NPN pair temperature and current. Music mode uses 2× oversampling on the NPN drive and resistive diode networks. A synthetic saturation test reduced the folded 18 kHz component from 0.284 to 0.029.
5. Explore 17 Monotron probes with 58 schematic values. Q11 bias and the D1/D2 clamp are audible separately. Oscillator, transistor and delay chip behavior remain approximate. Hardware fidelity is unverified.

For hosted AC export, install the ngspice shared library and the review dependencies. The [VPS procedure](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/deployment.md) prepares the Korg reference, checks a 0.5 V divider and restores the previous revision if a local check fails.

[Recognition evidence](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/recognition.md) · [Monotron model](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/references.md#monotron-scope) · [Roadmap](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/roadmap.md)
