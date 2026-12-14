# Studio measurements and validation

Use **Circuit library** to search by name, category, ID or designer. Choose **Convert circuit** to import a file. The Inspector describes the active circuit. The listening probe controls live playback and the measurement graph. Vult export and validation always target OUT.

| Library view | Available work |
| --- | --- |
| Simulation | Edit components, probe nodes, inspect the model and capture runs. The variable RC example supports simulation only. |
| Partial model | Test the Monotron R71/C21 branch with R73 and the test load. **Inspect source branch** opens the pin audit and links to the separate behavioral player. |
| Model & audio | Inspect the Wave Animator record and download its reference audio, netlist, source and evidence. |
| Open player | Open the relaxation oscillator and its trace comparison in a separate tab. |

## Measure

RMS, absolute peak and DC offset use the most recent 4,096 probe samples before monitor gain and soft clipping. The live rate follows the audio device when listening. The simulation runs independently when playback is off.

The response graph uses a separate, zero-state 48 kHz simulation. It evaluates an 8,192-sample impulse at 121 logarithmically spaced frequencies from 20 Hz to 20 kHz. The table reports gain and phase at the pitch control, interpolated −3.0103 dB crossings relative to the sampled in-band peak, and the index of the maximum absolute impulse sample. Peak latency excludes device and operating system delays. Responses with an unsettled final sample or more than 32 non-ground nodes are unavailable.

The THD estimate uses a coherent sine near the selected pitch. The solver discards the first 8,192 samples and evaluates harmonics 2 through 10 below Nyquist on the next 8,192. A linear model can have negligible THD even when real hardware distorts.

## Compare

Choose a pair and press **Prepare audio**. Switch between **Listen A**, **Listen B** and **Difference** during playback. The streams start together and loop for two seconds. **Match RMS** scales B for listening and subtraction. The report preserves raw RMS values, RMS of A minus B and the playback gain. A common peak limit protects playback levels. Begin at low volume.

| Pair | A | B |
| --- | --- | --- |
| Input vs output | Selected stimulus | Simulated OUT |
| Original vs modified | Original loaded values | Current slider values |
| Simulation vs Vult | Simulated OUT | Freshly compiled model output |
| SPICE vs Vult | Five steady-state tones reconstructed from stored ngspice AC points | Same tones rendered from the Vult impulse spectrum |
| Hardware vs Vult | Local output WAV after delay and calibration correction | Compiled output for the downloaded stimulus |
| Selected runs | Earlier saved netlist | Later saved netlist |

The audio test uses 48 kHz, a quarter-scale stimulus and deterministic noise. Test history re-renders matched inputs at the saved probe. It does not replay the exact live sample window. The SPICE listening mode represents five frequency points, with no transient or nonlinear information.

For a physical comparison, save the stimulus WAV, play it through the device under controlled conditions, and record its output as a standard mono 48 kHz WAV. Use at least two seconds after the leading delay, up to 24 MB. Set **Delay** in samples and **Calibration ratio** to the measured output volts per full scale divided by the input volts per full scale. Document the hardware revision, gain, load and alignment in **Setup**. The file stays local. The report includes its name and settings. A comparison alone leaves hardware at **Review**. Keep the original recording with the [physical trial](physical-validation.md).

## Validate and export

**Inspector → Validation → Run validation** tests the current OUT signal with the locked compiler. The browser and compiled Vult impulse responses must agree within 0.000001 absolute error over 8,192 samples. When a matching stored netlist exists, the Vult response must also agree with ngspice to within 0.001 dB and 0.01° at 125, 500, 2,000, 6,000 and 12,000 Hz. Analog test frequencies use the bilinear map `48000 / π × tan(π f / 48000)`. This tests numerical implementation at the selected points. It does not establish broadband analog or hardware equivalence.

The index matches component IDs, pins and values at 14 significant digits. Changing a component can remove the SPICE reference. A browser-only comparison with compiled Vult reports its scope explicitly. Recognition and connectivity require separate source review. Unsupported models cannot pass compilation. Changing settings clears the active results.

- **Capture run** saves a snapshot in this tab. Capture after validation to preserve the evidence.
- **Test history** compares two runs with matching stimulus, probe and rate. Export JSON for the full history or CSV for the measurement summary.
- **Export report** downloads schema version 2 with the current snapshot and session history. It includes model settings, netlist, available Vult source, measurements, comparison settings, test scope, thresholds and errors. The independent comparison field is `ngspice_ac` only when the stored SPICE points were tested.
- **Export Vult** downloads the currently supported model. Keep the original input and Git revision with the report. Reloading clears the session.
