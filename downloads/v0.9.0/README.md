# Circuit2DSP 0.9.0

Export supported passive networks to Vult or C++17, check pin assignments and audition a circuit with independent input monitoring.

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/circuit2dsp-0.9.0.zip) · [tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/circuit2dsp-0.9.0.tar.gz) · [SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/SHA256SUMS.txt) · [Standalone Monotron player](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/poc-00.html)

## What changed

- Export wave digital filters from the local Studio service. Compare symbolic responses and run offline coupled diode diagnostics against ngspice.
- Check KiCad pin numbers and follow component symbols into the Studio audit.
- Freeze aligned traces, inspect peak levels and route local audio through the standalone Monotron AUX input.

## Try a wave digital filter

1. [Verify and extract the archive](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/docs/install.md). Run the local Python service and open its home page.
2. Select **RC low-pass** and choose **WDF** next to **Export Vult**. Follow the [export guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/docs/controls.md#export-wdf) to select the target.
3. Compare the filter with the original signal in **Play music** at low volume. Leave microphone monitoring off until the output is isolated.

## Check a conversion

Follow the [build guide](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/docs/build.md#automatic-conversion) to compare a scan with a separate KiCad reference. A successful export includes the netlist, compiled-model measurements and Vult source. A broken lead should stop the export.

## Verification and limits

The verification suite checks bundled netlists against ngspice, compares compiled Vult in Chromium and rejects the open-lead control. WDF export covers supported fixed passive networks. Coupled diode measurements are offline simulations. Physical response, audio device latency and DAW compatibility require separate tests.

[Source](https://github.com/mdmarinato/circuit-to-dsp/tree/v0.9.0) · [Build](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/docs/build.md) · [License](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/LICENSE)

## Credits and privacy

Circuit2DSP by [mdmarinato](https://github.com/mdmarinato). [Vult](https://www.vult-dsp.com/) by Leonardo Laguna Ruiz. Thanks to the ngspice and KiCad contributors. [Component licenses and credits](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/docs/licenses.md)

For private schematics, [run locally](https://github.com/mdmarinato/circuit-to-dsp/blob/v0.9.0/docs/install.md#run-locally). Online conversion sends your design to the server. [Security reports](https://github.com/mdmarinato/circuit-to-dsp/blob/main/.github/SECURITY.md)
