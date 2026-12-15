# Studio controls

[Circuit2DSP](../README.md) · [Documentation](README.md)

Choose a category in **Circuit library**, then select a circuit. All 15 entries open in the same bench with **Overview** selected in the Inspector. **Listen** and **Export Vult** follow the selection. Switching circuits stops the previous audio. Open **Validation** to check which evidence applies to the active circuit.

| Category | Circuits | What to check |
| --- | --- | --- |
| Effects | Monotron Delay | Set pitch, LFO, filter and delay. Choose one of seven probes. **Simulate R71 branch** isolates the audited network. [Signal path and limits](references.md#monotron-scope) |
| Filters | RC low-pass, RC high-pass, loaded RC ladder, three series RLC outputs and Sallen-Key low-pass | Edit values, probe nodes and capture runs. **Run validation** compares OUT with compiled Vult and checks matching ngspice data. |
| Filters | RC ladder with potentiometer | Set VR1, listen, validate the response and export the selected position. |
| Oscillators | Relaxation oscillator | Adjust timing resistance and capacitance. Switch between the Schmitt trigger and buffered output. Compare the stored CircuitJS and Vult traces, frequency and RMS error. The four-second preview repeats a Vult cycle with DC removed. |
| Wave shaping | Symmetric diode clipper and Schottky bypass | Select a sine wave, listen at OUT and adjust R1. Inspect the [DC transfer curve](validation.md#diode-networks) and compare input with output. |
| Wave shaping | BMC011 Wave Animator | Adjust the three LFO pots, listen to each probe, read the pin audit, inspect the SPICE netlist and download the model or record. Hardware comparison is pending. |
| Wave shaping | CGS26 Analog Logic | Set B and C while A follows the input. Listen to the minimum, maximum or either inverted output. |
| Wave shaping | NPN differential drive | Adjust the matched collector loads, gain and capacitance. Compare the signal before and after the RC load. |

Open **Compare with original** alongside the bench. **Open source file** provides direct access if the publisher prevents embedding. On BMC011, Falstad and NPN drive, **Save probe WAV** follows the probe and **Download Vult** saves the current component settings. **Nominal reference** keeps the original measurements separate from edits.

**Convert circuit** imports a file. For editable circuits the listening probe controls playback and the measurement graph. Vult export and validation target OUT. Reference models expose their recorded evidence and source in the same Inspector. On Monotron Delay and CGS26, Vult export includes the selected probe and control settings.

## Adjust a circuit

Use a slider for continuous changes, the preset selector for repeatable values and **Reset** to restore a component. The Components tab compares original and current values. Each edit clears the previous validation. Capture a run before changing settings to compare it later.

**RC ladder with potentiometer** models a 22 kΩ potentiometer wired as a two-terminal variable resistor. Select 50% for 11 kΩ. **Run validation** compares the browser solver and compiled Vult at that position. Reset VR1 to 100% to restore the nominal ngspice comparison. The minimum is 1% (220 Ω) to avoid a zero-resistance branch.

In local Vult exports, `process(x)` uses the selected position. Call `filter_sample(x, setting)` to vary the resistance while retaining capacitor state. The two-stage model supports one variable series or load resistor. The model does not simulate a three-terminal divider.

### Switch the signal path

Both RC ladders have two ideal switches under **Signal path**. **Output capacitor** connects either C2 or C3 between OUT and ground. **Output load** connects or disconnects a 22 kΩ resistor across those nodes. Use the arrow keys on the selector and Space on the load button. The status line names the connected capacitor and load state.

Changing a contact rebuilds the active netlist, clears earlier measurements and preserves component adjustments. Inspect **Netlist** to see the connected parts. **Export Vult** uses that wiring. Choose another position and export again for a different topology. The model omits contact bounce and switching transients.

Each ladder has four nominal ngspice comparisons. The nine linear reference circuits and six extra switch configurations give 15 reference responses. Edited component values require a new comparison. A captured run includes the contact positions and active netlist.

## Check an exported setting

For a 50% potentiometer setting, inspect `process(x)` in **Vult source**. It should call `filter_sample(x, 0.5)`. If a hosted export shows `1.0` instead, [run Studio locally](install.md#run-locally) and export again. The browser validation passes the setting directly to the compiled filter. It can pass even when the default in `process(x)` is wrong. A proxy must [forward the setting on both routes](deployment.md#check-a-public-deployment).

[Measure the output](validation.md) · [Import your own circuit](import.md)
