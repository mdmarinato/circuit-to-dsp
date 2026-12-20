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

### Standalone Monotron player

Open [the player](https://circuit2dsp.mdmarinato.dpdns.org/references/poc-00) or run the [local build](install.md#run-locally) and visit `/references/poc-00`. The following AUX controls are on the development branch. Use the **?** controls for input and knob guidance.

1. Set a low volume and use headphones. Slide on the ribbon, or focus it and hold Space. Arrow keys change pitch. Cycle **Mode** through standby, triangle and square. Drag a knob, use the arrow keys or double-click to reset it.
2. On HTTPS or localhost, press **AUX** and allow microphone access. Choose a microphone or interface if the browser lists more than one. To capture PC playback, select a loopback input provided by your operating system or interface. The browser does not automatically capture desktop sound.
3. Check the input meter. Listening starts muted when capture begins. Turn **Monitor** on to hear the input through the filter and delay. Leave the ribbon untouched for external audio alone. Use the output selector when available or choose headphones in system settings.
4. **Monitor** mutes listening while keeping capture active. **AUX off** releases the input. **Standby** releases it and resets the delay. The signal stays in this browser.

## Monotron scope

| Path | Evidence |
| --- | --- |
| Instrument | The [48 kHz Vult model](../web/references/monotron_delay.vult) drives the Studio bench and standalone player. The 21 probes cover F1, F2, C4 rail drop, the estimated delay clock, Q11 bias shift, the D1/D2 clamp, headphones, speaker, VCO (TP11), LFO (TP10), IC4D mix, Q12, Q13, F3, VCF audio, PT2399 send and wet pins, the filtered return, feedback at R58 and both IC6A pins before output coupling. |
| PDF extraction | The general extractor found 142 candidate components. It found value text for 132 and connected at least one pin on 63. These counts measure extraction coverage. For this exact revision the CLI binds 65 positive component values, including 64 from vector inspection and C43 from the combined rating and value. R63 and R86 are checked separately. |
| Branch | **Inspect source branch** opens the [pin audit](../circuit2dsp/monotron_audit.py). **Simulate R71 branch** isolates R71, C21, R73 and a test load for ngspice comparison. An open wire blocks export. **Play full instrument** restores the instrument. |

### Oscillators, supply and clock

C9 accumulates and reflects charge at estimated Schmitt thresholds. F1 buffers its ramp. IC2D integrates onto C8 and the fractional reset retains charge across samples. F2 uses R36 as a load. The oscillator currents come from the pitch and rate controls. The F1 load and switching thresholds are estimates. The extraction checks the C8 feedback, C9 and F1, Q4 and F2, R35 and Q8, R36 and the shared R5/R8 divider node.

The rail approximation uses 0.5 V feedback, R5/R8, a 3 Ω source impedance, C4 and the previous sample's output current. C4 has a reviewed value only. The PT2399 model estimates 0.66 million clock periods per buffer and rolls off the signal before storage. Its clock probe uses 10 MHz per displayed volt. These approximations omit individual converter bits, boost switching, noise and startup.

### Mixer and transistor filter

IC4D sums the oscillator through C12 and R55, the mono line signal through R41, R42, R56 and C15, and the delay return through C20 and R58. R61 sets the inverting gain. The [contact checks](../circuit2dsp/monotron_audit.py) resolve the separate C12 and R59 labels by requiring unique symbols on the reviewed wires. They also check the R60, R47 and R51 connections to Q11, the shared Q12/Q13 bias and the opposed IC4C diodes. This mapping applies only to the pinned Korg page.

The Vult model solves the two filter nodes together using trapezoidal states for C18, C19 and C21. R65 and R78 load the R73 and series R71/C21 feedback network. The audio bus feeds back with one sample of latency. Use **Q12 · C18** and **Q13 · C19** to inspect the two stages before IC4C.

IC4A uses R54 and R57 with the R47, R52 and R51 emitter network. The Q11 bias estimate includes R60 and assumes 25 µA at rest. TP12 uses an estimated −45 mV per natural log unit relative to 1800 Hz, with 0.5 ms smoothing. The small-signal conductance scales as `2π × 1800 × exp(shift / VT) × √(C18 × C19)`. Each junction uses the previous sample's voltage drop and a bounded tanh current with a 52 mV scale. Cutoff controls nominal conductance. The resulting filter corner also depends on loading and feedback. R59, R69 and C17 set the IC4C gain with opposed D1/D2 junctions across R59. The five-step solver assumes 0.1 nA saturation current and an emission coefficient of 1.75. C26 uses the send resistance as its approximate load.

The [Korg symbol reader](../circuit2dsp/monotron_symbols.py) removes the internal channel strokes from the wire graph for F1, F2 and F3. With **Wire groups** enabled, select F3 to see its drain, gate and source on separate wires. The gate connects to Q13 and C19. The source feeds R67 and IC4C. Shorting gate to source fails the contact checks. The drawing convention and package orientation apply only to the pinned file digest.

The **F3 source · R67** probe reports the AC component of the source voltage. The model solves `Vs = R67 × Idss × max(0, 1 + (Vg − Vs) / |Vp|)²` in the saturation region and subtracts the zero-input operating point. R67 is 10 kΩ on the drawing. The assumed Idss of 0.3 mA and pinch-off voltage of −0.8 V preserve the previous nominal gain of 0.75 for small inputs. The model omits rail limits, parasitic capacitance and dynamic bias. F1 and F2 have traced terminals only.

### PT2399 delay

Select **IC5** in the schematic inspector. The reader checks the package outline and eight regularly spaced leads on each side. Pin numbers follow the reviewed orientation. Pins 3 and 4 share a ground wire. The checks cover VR6A and R80 at pin 6, C23 at pins 9–10, C28 at pins 11–12 and the active filter contacts. Delay time remains a direct control in milliseconds. The estimated clock law maps the 30–340 ms range to R80 plus a linear fraction of VR6A.

| Path | Model at 48 kHz |
| --- | --- |
| Send, pin 15 | C27 input coupling and an inverting second-order multiple-feedback filter using R79, R74, R75, C24 and C25. |
| Delay memory | A 16,384-sample ring with a fractional tap, bounded to 30–340 ms. The first sample uses the requested time. Later changes have a 12 ms smoothing time constant. |
| Wet output, pin 14 | A second multiple-feedback filter using R82, R77, R76, C31 and C29. The R82 value comes from the intact vector label. |
| Return | R81 drives C30 in parallel with the C33 and VR7A branch. The return probe precedes the wiper. **Feedback · R58** measures the voltage across R58 after C20. High settings can sustain echoes. |

Both active filters use the bilinear transform. A soft limiter and two poles approximate the clock-dependent loss. Each pole uses a 47 nF capacitor from the drawing (C23 or C28) with an assumed equivalent resistance of `220 Ω × √(delay / 30 ms)`. This approximation omits the chip's internal modulator and clock noise.

With normalized feedback `f`, the wiper position is approximated as `a = f²`. The wiper resistance is `VR7A × a × (1 − a)`. The solver updates C30, C33 and C20 together so the wiper current loads the return path. The control taper is an estimate. The [compiled checks](../scripts/check_monotron.cjs) exercise 21 probes, the F3 current equation, zero and full feedback, delay onset, time changes and release. Hardware measurements remain pending.

### Output coupling

Headphones use C41 and R87 in series with R88 and C45 in parallel feedback. The speaker uses C32, R84 and R85 with R89 and C42 in parallel feedback. The [pin checks](../circuit2dsp/monotron_audit.py) verify shared wire groups. C40 is marked CE and is modeled as a link. R63 and R86 must both read 0 Ω. The extractor uses the label below C44 to distinguish its 330 µF from the neighboring 6.3 V 100 µF label on C43.

| Probe | Schematic output | Assumed load | Output coupling corner |
| --- | --- | --- | ---: |
| Headphones | IC6A pin 7 through C44 and R63 to CN3, shunted by R64 (470 Ω) | Two 32 Ω channels in parallel, 15.47 Ω including R64 | 31.17 Hz |
| Speaker | IC6A pin 1 through C43 and R86 to the internal speaker | 8 Ω | 198.94 Hz |

Choose the corresponding **IC6A** probe to hear the signal before the coupling capacitor. These corners describe the final high-pass stage alone, using `1 / (2πRC)`. The schematic specifies the speaker diameter and power but gives no load impedance. The model treats the two paths as separately available monitors and omits jack switching, transducer frequency response and acoustic output.

The [output tests](../tests/test_monotron_audit.py) compare both ideal inverting amplifiers with ngspice, first at the IC pins and then through the coupling capacitors into the stated loads. The test bypasses the nonlinear limiter. A 96,000-sample unit impulse at 48 kHz covers 32 logarithmic points per configuration from 20 Hz to 20 kHz after bilinear frequency mapping. All four configurations passed the maximum absolute complex transfer error limit of 10⁻⁶.

The oscillator, transistor filter, PT2399 internals, output loads and control response are approximations. Full pin recovery, supply and bias behavior, and calibrated hardware comparisons are still open. [Physical validation plan](testing.md#monotron-delay-complete-circuit)

## CGS26 analog logic

Ken Stone's [CGS26 module](https://sdiy.info/wiki/CGS_analog_logic_voltage_processor) compares three input voltages. In **Wave shaping → CGS26 Analog Logic**, A follows the signal. Set B and C independently. OR selects the maximum and AND the minimum. NOR and NAND invert those results. The [Vult model](../web/references/cgs26.vult) shares the inputs across the two banks, assumes unity span and omits the optional mixer and real device errors.

Studio recognizes the published [board photo](https://static.wikitide.net/sdiywikiwiki/f/fd/Cgs_photo_cgs26_analogic.jpg) and [logic drawing](https://static.wikitide.net/sdiywikiwiki/a/ae/Cgs_schem_cgs26_v12_analog_logic.gif) by SHA-256. A visual match for a resized or recompressed photo is tentative. Check it against the schematic. This lookup cannot recover hidden traces, identify an arbitrary PCB or verify the assembled hardware. The [mixer drawing](https://static.wikitide.net/sdiywikiwiki/2/29/Cgs_schem_cgs26_v12_analog_mixer.gif) stays in review. The [catalog record](../database/circuits/cgs26/record.json) stores links and fingerprints. Rights to the original drawings and photo remain with their respective owners.

[Recognition tests](recognition.md) · [Studio controls](controls.md) · mdmarinato

### PT2399 contact checks

The [instrument audit](../circuit2dsp/monotron_audit.py) checks the R83 supply link, C34 and C38 from pin 1 to ground, C35 on reference pin 2 and C36/C37 on pins 7/8. A swapped bypass contact blocks binding. The converter bandwidth and delay remain estimates. These connections establish neither the internal clock transfer nor measured noise or distortion.
