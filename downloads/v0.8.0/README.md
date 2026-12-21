# Circuit2DSP 0.8.0

Compare two circuits during playback and export supported schematics to Vult with a recorded ngspice comparison.

[ZIP](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/circuit2dsp-0.8.0.zip) · [tar.gz](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/circuit2dsp-0.8.0.tar.gz) · [SHA-256](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/SHA256SUMS.txt) · [Standalone Monotron player](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/poc-00.html)

## What changed

- Switch between the Studio probe and a second circuit without restarting playback or recording. Isolate bass or drums and export a WAV.
- Read single-sheet KiCad schematics and XML netlists in the local CLI. Check a scan against an independent reference before generating code.
- The standalone player checks PDF.js and its worker before running them. The local service asks browsers and proxies to avoid caching conversion results.

## Try the audio controls

1. [Verify and extract the archive](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/install.md). Open `web/circuit-studio.html`. Start **Play music → Groove** with the monitor low.
2. Choose **Bass only**. The drums and plucks should stop. Choose **Drums only** and **Through circuit**.
3. Press **Record**. Alternate between **A** (RC low-pass) and **B** (RC high-pass). Listen for the kick on A and the hi-hats on B. The beat should continue through the switch.
4. Switch to **Hear original**, then press **End take** and save the WAV. Check that the take includes the changes. See [audio controls](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/controls.md#play-music).

## Check a conversion

Follow the [build guide](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/build.md#automatic-conversion) to compare a scan with a separate KiCad reference. A successful export includes the netlist, compiled-model measurements and Vult source. A broken lead should stop the export.

## Verification and limits

All 16 bundled netlists passed their ngspice comparisons (11 AC, three transient and two DC plus transient). The high-pass scan matched its KiCad reference. The open-lead control produced no Vult export. These results cover the supplied examples. Physical circuit equivalence, device latency and DAW compatibility still need separate tests.

[Source](https://github.com/mdmarinato/circuit2dsp/tree/v0.8.0) · [Build](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/build.md) · [License](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/LICENSE)

## Credits and privacy

Circuit2DSP by [mdmarinato](https://github.com/mdmarinato). [Vult](https://www.vult-dsp.com/) by Leonardo Laguna Ruiz. Thanks to the ngspice and KiCad contributors. [Component licenses and credits](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/licenses.md)

For private schematics, [run locally](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/install.md#run-locally). Online conversion sends your design to the server. [Security reports](https://github.com/mdmarinato/circuit2dsp/blob/main/.github/SECURITY.md)
