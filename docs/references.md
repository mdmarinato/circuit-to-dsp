# Reference circuits

[Circuit2DSP](../README.md) · [Documentation](README.md)

[BMC011 Wave Animator](bmc011.md) · [Pin-level audit](bmc011.md#pin-level-audit) · [Hardware tests](testing.md)

## Falstad relaxation oscillator

Select **Relaxation oscillator** in **Circuit library** in Studio. The reference overlays CircuitJS and compiled Vult traces, reports their frequency difference and links the Vult source and original CircuitJS circuit. [Falstad circuit data](../fixtures/falstad/relaxation-oscillator.ctz) · [Vult model](../web/references/falstad_oscillator.vult) · [Measurements](../web/references/falstad-oscillator.json)

The circuit is a 5 V Schmitt trigger with a 100 kΩ / 10 kΩ positive-feedback divider. A 1 kΩ series resistor and the 99.5 kΩ active side of the potentiometer drive the 39 nF timing capacitor. The capacitor returns to the loaded midpoint of the 10 kΩ / 10 kΩ divider. The second op-amp buffers the timing node. The Vult model solves the charge and discharge of that loaded RC network in closed form and starts in steady state. Use `process(0.0)` for Audio Out and `process(1.0)` for Audio 2 with separate, synchronized instance states. Both outputs are in volts. Compile with `vultc -jscode -samplerate 48000 web/references/falstad_oscillator.vult`.

| Measurement | CircuitJS | Vult |
| --- | ---: | ---: |
| Frequency | 40.455 Hz | 40.587 Hz |
| Voltage range, Audio Out | −0.001 to 5.001 V | 0 to 5 V |
| Voltage range, Audio 2 | 0.215 to 4.785 V | 0.216 to 4.784 V |

The frequency difference is 0.33%. The phase-aligned RMS differences are 0.074 V on Audio Out and 0.008 V on Audio 2. CircuitJS was sampled through its timestep API at both audio output nodes, using the supplied circuit and its 15.625 µs maximum timestep. Both traces exclude startup and average cycles aligned at rising edges. The checked measurement file supports offline regression tests. For a fresh CircuitJS capture, run `node scripts/check_falstad_oscillator.cjs --capture` with Chromium and network access. Then run `node scripts/check_falstad_oscillator.cjs` to verify the checked report using the locked Vult compiler. [CircuitJS upstream](https://github.com/sharpie7/circuitjs1)

## Korg Monotron Delay

Open **Monotron Delay** in the library. **Open Monotron emulator** opens the POC 00 player in a new tab. **Inspect source branch** opens the pin audit.

The instrument is a behavioral player. The electrical audit covers the R71/C21/R73 branch and its open-wire control. Follow the [schematic preparation instructions](install.md#optional-features). Full schematic recovery and electrical validation of the complete instrument remain open.

## Monotron scope

| Block or path | Source |
| --- | --- |
| VCO and LFO | Generation and modulation templates in `circuit2vult/vultgen/templates.py`. |
| VCF and amplification | Behavioral filter and amplifier templates with model-specific parameters. |
| Delay and power | PT2399 behavioral template and bias reference. |
| Routing and controls | Instrument template and `web/player-entry.vult`. SHA-256 selects the reference PDF for the experimental pipeline. |
| R71/C21/R73 | Independent electrical audit in `circuit2dsp/monotron_audit.py`. Graph and netlist paths emit identical Vult for the intact branch. The open-wire control blocks netlist export. Studio compares the isolated branch against ngspice. |

See the [integrated Studio direction](roadmap.md#integrated-studio-direction) for planned work on upload, measurements, recognition, and the circuit record.
