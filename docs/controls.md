# Studio controls

[Circuit2DSP](../README.md) · [Documentation](README.md)

Open **Circuit library** to browse the circuit atlas. Search or filter by category, then select a labelled circuit bubble to open its existing workspace. A check mark identifies the current circuit. The short label describes the model or reference available; it is not a hardware-validation badge. The atlas does not start audio or add another catalog. Press Enter on the single search result to open it; Escape closes the library. All 15 entries open in the same bench with **Overview** selected in the Inspector. **Listen** and **Export Vult** follow the selection. Switching circuits stops the previous audio. Open **Validation** to check which evidence applies to the active circuit.

| Category | Circuits | What to check |
| --- | --- | --- |
| Effects | Monotron Delay | Set pitch, LFO, filter and delay. Choose one of 21 probes. **Simulate R71 branch** isolates the audited network. [Signal path and limits](references.md#monotron-scope) |
| Filters | RC low-pass, RC high-pass, loaded RC ladder, three series RLC outputs and Sallen-Key low-pass | Edit values, probe nodes and capture runs. **Run validation** compares OUT with compiled Vult and checks matching ngspice data. |
| Filters | RC ladder with potentiometer | Set VR1, listen, validate the response and export the selected position. |
| Oscillators | Relaxation oscillator | Adjust timing resistance and capacitance. Switch between the Schmitt trigger and buffered output. Compare the stored CircuitJS and Vult traces, frequency and RMS error. The four-second preview repeats a Vult cycle with DC removed. |
| Wave shaping | Symmetric diode clipper and Schottky bypass | Select a sine wave, listen at OUT and adjust R1. Inspect the [DC transfer curve](validation.md#diode-networks) and compare input with output. |
| Wave shaping | BMC011 Wave Animator | Adjust the three LFO pots, listen to each probe, read the pin audit, inspect the SPICE netlist and download the model or record. Hardware comparison is pending. |
| Wave shaping | CGS26 Analog Logic | Set B and C while A follows the input. Listen to the minimum, maximum or either inverted output. |
| Wave shaping | NPN differential drive | Adjust the matched collector loads, gain, capacitance, temperature and tail current. Compare the signal before and after the RC load. |

Open **Compare with original** alongside the bench. **Open source file** provides direct access if the publisher prevents embedding. On BMC011, Falstad and NPN drive, **Save probe WAV** follows the probe and **Download Vult** saves the current component settings. On BMC011 it also follows the selected probe; LFO and IN downloads are named separately from OUT. **Nominal reference** keeps the original measurements separate from edits.

Use **Audit** to jump to the Inspector for the current circuit. Select **Components** to check labels and **Validation** to inspect the available comparisons. The diagram uses electrical symbols for resistors, capacitors, inductors and diodes. Select a node to change the listening probe. Hover, focus or tap a **?** for help and related guides. Press Escape to close it.

**Convert circuit** imports a file. For editable circuits the listening probe controls playback and the measurement graph. Vult export and validation target OUT. Reference models expose their recorded evidence and source in the same Inspector. On Monotron Delay and CGS26, Vult export includes the selected probe and control settings.

## Read the circuit

The key below the schematic shows only the parts in the current circuit. Match their letters and colors to the controls and the Inspector. Resistors (R, amber) limit current. Capacitors (C, sky blue) store charge. Inductors (L, violet) store magnetic energy. Diodes (D, coral) favor one current direction. Op-amps (O, pink) amplify voltage differences.

The white ring marks the listening probe. Larger dots indicate greater voltage magnitude. Green and rose show the sign relative to ground (0 V). Open **Equations** for the node voltages.

## Export WDF

Use the [local Python service](install.md#run-locally). If only the playback controls appear, check that you opened the service root and that the installation includes WDF support.

Start with **RC low-pass**. Choose **WDF** beside **Export Vult**. Download **Circuit.vult** for 48 kHz or **Circuit.hpp** for C++17. Both use the current values and measure OUT. Moving the listening probe does not change the exported output.

Studio accepts up to 32 fixed resistors, inductors and capacitors in a series or parallel network from IN to ground with a direct OUT-to-ground component. Active devices, potentiometers and bridge networks cannot use this export. The ordinary **Export Vult** path stays available for compatible models.

These source files are generated on demand. Use the [local CLI](engine-study.md#circuit2wdf-in-practice) for a C++ bundle with a numerical verification report.

## Play music

Choose a filter and open **Play music**. Set **Monitor** low, press **Start**, then move **Wet mix** between dry input and processed output. The waveform and recording follow the mix before monitor gain. The meter and voltage comparisons on the bench keep their own test signal and solver state. **Listen** and **Play music** stop each other.

**Compare two circuits.** A follows the Studio circuit, component settings and listening probe. Click its name to open the library. Choose a second simulation from the B menu to hear its OUT at stock settings. Press **Hear A** or **Hear B** to crossfade over 10 ms without restarting the source or the recording. Both models run continuously. The gray line shows the source and each colored line shows the corresponding normalized response before effects. The Output trace follows the recorded mix. Each peak in dBFS covers the displayed 10 ms of left-channel audio. **Fit traces** scales all traces together from 1× to 64× for quiet passages. It only changes the display. Peak readings, audio and recorded levels stay unchanged. **Freeze traces** holds the waveforms and peak readings while playback and recording continue. Use **Resume traces** to return to live readings. Use the bench to inspect simulated voltages.

Try RC low-pass on A and RC high-pass on B. Set Wet mix to 100%, choose **Drums only** and listen for the kick on A and the hats on B. **Hear original** bypasses processing. Selecting A or B restores processing, sets a fully dry mix to 100% wet and sends a solo drum kit through the circuit. Library changes affect A. B stays available for comparison.

The engine allows seven frames at 48 kHz (about 0.146 ms) for the filters used by circuits that process audio at 96 kHz. The original input, parallel drums and both circuit paths share this timing even when neither circuit uses oversampling. Drive changes leave the original input untouched. Each circuit and effect retains its own phase response and delay.

Replacing A during playback fades in its processed signal over 5 ms. The original input and parallel drums keep their levels throughout the change. Replacing an audible B crossfades between the two B responses over 5 ms. Further choices during that fade are queued, keeping only the latest selection.

| Source | How to play |
| --- | --- |
| Groove | **Full groove** combines bass and plucks with the selected drum pattern. **Bass only** mutes plucks and both drum routes while preserving the kit settings. **Drums only** mutes pitched notes and selects Breakbeat if the pattern was Off. Set drum level and tempo between 60 and 180 BPM. |
| Test signals | Select a local two-second test signal: 1 kHz sine, three-tone set (125 Hz, 1 kHz, 8 kHz), 20 Hz–20 kHz sweep, impulse train or deterministic noise. They have bounded peak level and run through the same playback and recording pipeline. Choose **Loop test** for continuous audition. The probe input menus also include triangle and harmonic multitone. |
| Audio file | Choose or drop one browser-decodable file up to 24 MB and 180 seconds. Mono averages both channels. Stereo keeps independent circuit histories. Enable **Loop** to repeat. Otherwise the circuit gets one second of silence at the end. |
| Mic / AUX (line in) | Open **Mic / AUX** from the probe or choose it in Play music. Select System default or an available microphone, line input, USB interface, or OS-provided loopback device. Refresh the list if needed, then press **Enable mic** on HTTPS or localhost and allow access. Selecting or refreshing never starts capture. Monitoring starts off; changing input or pressing Stop releases the old capture. |
| Keys / MIDI | After **Start**, touch the keys or use A W S E D F T G Y H U J K for C4 through C5. On a browser with Web MIDI, select **Connect MIDI** and a device. The last held note wins. Velocity, pitch bend within two semitones and controllers 120 and 123 are supported. CC 1 moves Wet, CC 7 moves Monitor and CC 74 moves Drive. Pitches are limited to 30–1760 Hz. |

**Record with monitoring off.** Once the mic is live, press **Record** to capture the Output mix. **Hear original** records the dry signal. To listen while recording, put on headphones, set **Monitor** low and check **Monitor input**. Neither the checkbox nor the monitor level changes the WAV. **Stop**, closing Play music, hiding the tab or changing source, channel count or Studio circuit releases the input. Each new session starts with monitoring off, even after recalling a preset.

For an audible filter test, select **Drums only** and **Through circuit**. A low-pass filter softens the hats. A high-pass filter cuts the kick. Switch circuits in the library while the groove runs. **Hear original** bypasses the effect without changing transport position. **Alongside** mixes unfiltered drums after the circuit. Similar circuit responses can still sound alike.

Under **Effects, recording format and presets**, choose mono or stereo before starting. Input drive sets the level going into the circuit. Choose two effects in series, then mix wet and dry. The NPN preamp uses a 9 V divider-biased common emitter with a finite current limit. The op-amp effect models gain 6, ±3 V rails, a 12 kHz pole and a 0.1 V/µs slew limit. The echo uses a 250 ms left tap and a 350 ms right tap. Four local mix slots retain the routing, groove, gains, effects and recording options. Circuit parameters, device permissions and media are separate.

**Record**, **End take** and **Save take** create a mono or stereo 16-bit WAV of up to two minutes. The performance engine runs at 48 kHz in an AudioWorklet on HTTPS and localhost with browser support. A local file page or older browser uses the main-thread fallback. Choose 44.1, 48 or 96 kHz for WAV output. Other rates use offline resampling. Actual latency depends on the browser, device and load. Starting a new recording replaces the previous in-memory take. Save it before leaving. Audio and MIDI stay in the browser. **Wet mix** and **Monitor** are excluded from [native builds](plugins.md).

On Monotron, notes drive the ribbon. File and line modes silence the ribbon and use full line input during playback. The standalone relaxation oscillator has no audio input. After [AC validation](recognition.md#review-an-ac-network), **Open in music** loads the normalized circuit for audition. Changes to the review invalidate that action.

## Adjust a circuit

Use a slider for continuous changes, the preset selector for repeatable values and **Reset** to restore a component. The Components tab compares original and current values. Each edit clears the previous validation. Capture a run before changing settings to compare it later.

**RC ladder with potentiometer** models a 22 kΩ potentiometer wired as a two-terminal variable resistor. Select 50% for 11 kΩ. **Run validation** compares the browser solver and compiled Vult at that position. Reset VR1 to 100% to restore the nominal ngspice comparison. The minimum is 1% (220 Ω) to avoid a zero-resistance branch.

In local Vult exports, `process(x)` uses the selected position. Call `filter_sample(x, setting)` to vary the resistance while retaining capacitor state. The two-stage model supports one variable series or load resistor. The model does not simulate a three-terminal divider.

### Build a fixed loaded divider

Open **Circuit library → Build fixed divider**. Enter the linear position
from ground, source resistance, track resistance and load. **Preview netlist**
shows the original resistor network without changing the active circuit.
**Download .cir** saves those exact bytes; **Open in Studio** loads them through
the normal importer and does not start playback.

The defaults are 25%, 1 kΩ source, 100 kΩ track and 33 kΩ load. At 100%,
the wiper joins the top of the track. At 0%, the wiper is ground, so Studio
refuses to export a separate OUT. Neither endpoint introduces a fake
resistance. This is a fixed model with ideal resistors, not a physical-device
measurement or a live three-terminal potentiometer. To choose a different
position, build another snapshot rather than editing a single track resistor.

### Switch the signal path

Both RC ladders have two ideal switches under **Signal path**. **Output capacitor** connects either C2 or C3 between OUT and ground. **Output load** connects or disconnects a 22 kΩ resistor across those nodes. Use the arrow keys on the selector and Space on the load button. The status line names the connected capacitor and load state.

Changing a contact rebuilds the active netlist, clears earlier measurements and preserves component adjustments. Inspect **Netlist** to see the connected parts. **Export Vult** uses that wiring. Choose another position and export again for a different topology. The model omits contact bounce and switching transients.

Each ladder has four nominal ngspice comparisons. The nine linear reference circuits and six extra switch configurations give 15 reference responses. Edited component values require a new comparison. A captured run includes the contact positions and active netlist. When you compare two captured runs, the comparison JSON includes both saved run IDs, circuits, netlists and probes in A/B order. The top-level circuit and netlist describe A, not the circuit currently in the editor.

## Check an exported setting

For a 50% potentiometer setting, inspect `process(x)` in **Vult source**. It should call `filter_sample(x, 0.5)`. If a hosted export shows `1.0` instead, [run Studio locally](install.md#run-locally) and export again. The browser validation passes the setting directly to the compiled filter. It can pass even when the default in `process(x)` is wrong. A proxy must [forward the setting on both routes](deployment.md#check-a-public-deployment).

[Measure the output](validation.md) · [Import your own circuit](import.md)

## Registered source case catalog

Open **Source case catalog** from Studio to see all registered
source-backed cases, including cases that are blocked or require review.
Filter by source, status or local text search; all records remain
available without JavaScript, and no audio or upload is required.
A known scoped profile does not certify a whole circuit or hardware.
The catalog records observed evidence and remaining gates separately.

The reviewed Adder, Attenuverter and Bus Driver records link to their
explicit fixed numerical references. These links do not make other
circuits playable or enable any unqualified export. Repository receipt
links refer to main after integration; local ZIP/TAR packages contain
the evidence paths and generated catalog. The offline catalog can be
regenerated with `python scripts/build_source_catalog_page.py`.
