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

Select **Effects → Monotron Delay** or drop the [Korg schematic dated 2012-02-22](https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf) into Studio. The file digest identifies the supported revision. [Prepare the PDF locally](install.md#optional-features) for the pin audit.

Set the ribbon gate to **On** and vary pitch, LFO rate, depth and waveform. To hear an external stimulus alone, turn the gate off and raise **Line input**. The feedback control returns the delayed signal to the mix before the filter. The delay spans 30–340 ms. Choose a probe and export the active settings.

## Monotron scope

| Path | Evidence |
| --- | --- |
| Instrument | The [48 kHz Vult model](../web/references/monotron_delay.vult) drives the Studio bench and standalone player. Probes cover headphones, speaker, VCO (TP11), LFO (TP10), IC4D mix, VCF and PT2399 return. |
| PDF extraction | The general extractor found 142 candidate components. It found value text for 132 and connected at least one pin on 63. These counts measure extraction coverage. For the recognized revision the CLI binds 18 values. These cover R71, R73 and C21, the R55/C15 input, the R79/C27 and R75/C25 delay path and the nine output components below. |
| Branch | **Inspect source branch** opens the [pin audit](../circuit2dsp/monotron_audit.py). **Simulate R71 branch** isolates R71, C21, R73 and a test load for ngspice comparison. An open wire blocks export. **Play full instrument** restores the instrument. |

Headphones use C41 and R87 in series with R88 and C45 in parallel feedback. The speaker uses C32, R84 and R85 with R89 and C42 in parallel feedback. The [pin checks](../circuit2dsp/monotron_audit.py) verify shared wire groups. The model treats C40 as a link and omits output coupling and loads.

The [output tests](../tests/test_monotron_audit.py) compare each ideal inverting amplifier before limiting with ngspice. A 96,000-sample unit impulse at 48 kHz covers 32 logarithmic points per branch from 20 Hz to 20 kHz after bilinear frequency mapping. The maximum absolute complex transfer error must stay below 10⁻⁶. Both branches passed.

The oscillator, transistor filter, PT2399 internals, output loads and control response are approximations. Full pin recovery, supply and bias behavior, and calibrated hardware comparisons are still open. [Physical validation plan](testing.md#monotron-delay-complete-circuit)

## CGS26 analog logic

Ken Stone's [CGS26 module](https://sdiy.info/wiki/CGS_analog_logic_voltage_processor) compares three input voltages. In **Wave shaping → CGS26 Analog Logic**, A follows the signal. Set B and C independently. OR selects the maximum and AND the minimum. NOR and NAND invert those results. The [Vult model](../web/references/cgs26.vult) shares the inputs across the two banks, assumes unity span and omits the optional mixer and real device errors.

Studio recognizes the published [board photo](https://static.wikitide.net/sdiywikiwiki/f/fd/Cgs_photo_cgs26_analogic.jpg) and [logic drawing](https://static.wikitide.net/sdiywikiwiki/a/ae/Cgs_schem_cgs26_v12_analog_logic.gif) by SHA-256. A visual match for a resized or recompressed photo is tentative. Check it against the schematic. This lookup cannot recover hidden traces, identify an arbitrary PCB or verify the assembled hardware. The [mixer drawing](https://static.wikitide.net/sdiywikiwiki/2/29/Cgs_schem_cgs26_v12_analog_mixer.gif) stays in review. The [catalog record](../database/circuits/cgs26/record.json) stores links and fingerprints. Rights to the original drawings and photo remain with their respective owners.

[Recognition tests](recognition.md) · [Studio controls](controls.md) · mdmarinato
