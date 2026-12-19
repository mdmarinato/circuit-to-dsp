# Circuit2DSP 0.8.0-rc.1

This candidate adds live filter comparison and verified conversion for supported schematics. [0.7.0](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.7.0) remains the stable release.

[ZIP](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0-rc.1/circuit2dsp-0.8.0-rc.1.zip) · [tar.gz](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0-rc.1/circuit2dsp-0.8.0-rc.1.tar.gz) · [SHA-256](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0-rc.1/SHA256SUMS.txt) · [Standalone Monotron player](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0-rc.1/poc-00.html)

## Test the Studio

1. [Verify and extract the archive](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0-rc.1/docs/install.md). Open `web/circuit-studio.html`. Start **Play music → Groove** with the monitor low.
2. Choose **Bass only**. The drums and plucks should stop. Choose **Drums only** and **Through circuit**.
3. Press **Record**. Alternate between **A** (RC low-pass) and **B** (RC high-pass). Listen for the kick on A and the hi-hats on B. The beat should continue through the switch.
4. Switch to **Hear original**, then press **End take** and save the WAV. Check that the take includes the changes. See [audio controls](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0-rc.1/docs/controls.md#play-music).

## Check a conversion

Follow the [build guide](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0-rc.1/docs/build.md#automatic-conversion) to compare a scan with a separate KiCad reference. A successful export includes the netlist, compiled-model measurements and Vult source. A broken lead should stop the export.

All 16 bundled netlists passed the ngspice comparison. Eleven use AC checks, three use transient checks and two use both DC and transient checks. The high-pass scan matched its KiCad reference. The open-lead control produced no Vult export. These results cover the supplied examples. Physical circuit equivalence, device latency and DAW compatibility still need separate tests.
