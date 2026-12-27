# Measure and compare circuits

[Circuit2DSP](../README.md) · [Documentation](README.md)

## Audit a circuit

1. Select **RC low-pass**, choose **sine** and listen at **OUT**. Check the original parts in **Inspector → Components**.
2. Choose **Validation → Run validation** and **Capture run**. Inspect gain, phase and the −3 dB crossing in **Measurements**.
3. Change R1. In **Compare**, select **Original vs modified**, choose **Prepare audio** and switch between **Listen A**, **Listen B** and **Difference**.
4. Capture again. Compare the two rows in **Test history** or download the full session with **Export report**. Reloading clears the history.

Nine linear circuits include ngspice AC measurements for 15 configurations. Two [diode networks](#diode-networks) include DC measurements. On either RC ladder, use [Signal path](controls.md#switch-the-signal-path) to change the output capacitor or disconnect the load. Other supported settings can still be checked against compiled Vult. Hardware comparisons require a paired recording and calibration. [Measurement methods, limits and exports](#validate-and-export) · [Hardware protocol](testing.md#physical-and-assistive-validation-for-circuit2dsp)

## Edited active networks

The converter can eliminate the ideal op-amp output current from a fixed companion network. It replaces the output current equation with the constraint that both inputs have equal voltage. Use `O1 out minus plus` with direct or resistive negative feedback. The [solver](../circuit2dsp/passive.py) rejects open branches, singular systems and undamped states. The limited amplifier and biased NPN in the [music chain](controls.md#play-music) are listening effects and stay outside a netlist export.

The [groove regression](../scripts/check_groove.cjs) uses the first 32,000 samples of the same 108 BPM sequence on both default RC filters. The bypassed signals match sample for sample. The RMS of the difference with the circuits engaged is about 0.316 full scale. A separate check covers muting and routing the drums. This is a routing test.

A separate local Chromium run rendered 48,000 samples at the default output for each of the 14 library entries with audio input. All signals were finite and nonzero. No two sample arrays were identical. The oscillator generates its own signal and was excluded. An additional 96 kHz stereo WAV test kept the same AudioWorklet recording active across the differential drive, Monotron, RC low-pass, symmetric clipper and RC high-pass on the legacy mount. These tests do not measure audible similarity or device latency.

The compiled inverting and non-inverting stages with 10 kΩ input or ground resistance and 22 kΩ feedback in parallel with 10 nF gave impulse sums of −2.2 and 3.2 within 10⁻¹⁰ at 48 kHz over 8192 samples. The red LED test drove 1 kΩ in series with DRED from −2.8 to 2.8 V in 201 steps. Peak current imbalance was below 10⁻¹¹ A for the stated law.

## Measure

RMS, absolute peak and DC offset use the most recent 4,096 probe samples before monitor gain and soft clipping. The live rate follows the audio device when listening. The simulation runs independently when playback is off.

For linear models, the response graph uses a separate, zero-state 48 kHz simulation. It evaluates an 8,192-sample impulse at 121 logarithmically spaced frequencies from 20 Hz to 20 kHz. The table reports gain and phase at the pitch control, interpolated −3.0103 dB crossings relative to the sampled in-band peak, and the index of the maximum absolute impulse sample. Peak latency excludes device and operating system delays. Responses with an unsettled final sample or more than 32 non-ground nodes are unavailable.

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

For a physical comparison, save the stimulus WAV, play it through the device under controlled conditions, and record its output as a standard mono 48 kHz WAV. Use at least two seconds after the leading delay, up to 24 MB. Set **Delay** in samples and **Calibration ratio** to the measured output volts per full scale divided by the input volts per full scale. Document the hardware revision, gain, load and alignment in **Setup**. The file stays local. The report includes its name and settings. A comparison alone leaves hardware at **Review**. Keep the original recording with the [physical trial](testing.md#physical-and-assistive-validation-for-circuit2dsp).

## Validate and export

**Inspector → Validation → Run validation** tests the current OUT signal with the locked compiler. For linear models, the browser and compiled Vult impulse responses must agree within 0.000001 absolute error over 8,192 samples. When a matching stored netlist exists, the Vult response must also agree with ngspice to within 0.001 dB and 0.01° at 125, 500, 2,000, 6,000 and 12,000 Hz. Analog test frequencies use the bilinear map `48000 / π × tan(π f / 48000)`. This tests numerical implementation at the selected points. It does not establish broadband analog or hardware equivalence.

The index matches component IDs, pins and values at 14 significant digits. Changing a component can remove the SPICE reference. A browser-only comparison with compiled Vult reports its scope explicitly. Recognition and connectivity require separate source review. Unsupported models cannot pass compilation. Changing settings clears the active results.

- **Capture run** saves a snapshot in this tab. Capture after validation to preserve the evidence.
- **Test history** compares two runs with matching stimulus, probe and rate. Export JSON for the full history or CSV for the measurement summary.
- **Export report** downloads schema version 2 with the current snapshot and session history. It includes model settings, netlist, available Vult source, measurements, comparison settings, test scope, thresholds and errors. The independent comparison field records `ngspice_ac` for frequency points, `ngspice_dc` for diode voltages or `not_run` when neither reference was tested.
- **Export Vult** downloads the currently supported model. Keep the original input and Git revision with the report. Reloading clears the session.

## Verified coverage

The current source tree has 15 Studio entries. Eleven editable models have nominal ngspice references, including the isolated Monotron branch. The [instrument and CGS26 models](references.md#korg-monotron-delay) have functional checks only. The oscillator uses CircuitJS traces and the Wave Animator has its own pin and audio checks. See [controls and export](controls.md#adjust-a-circuit) for the two-terminal potentiometer model.

| Input | Result |
| --- | --- |
| Vector RC, series RLC, ideal Sallen-Key and two-page ladder | Graph and model checks use native KiCad or netlist fixtures. Studio compares compiled Vult with browser impulse responses and ngspice. |
| Series RLC text netlists | OUT across the grounded capacitor, resistor, or inductor yields low-pass, band-pass, or high-pass Vult. The other two elements can exchange positions in the series path. |
| Two intact RC scans at 144 DPI | Both drafts match all four pin assignments, values and reference Vult at baseline and at 85%, 70%, 55% and 40% contrast. |
| Lower resolution and rotation | Small-angle alignment and one-pixel wire offsets are handled during proposal generation. Some degraded scans still require manual OCR correction or a better source scan. [Degraded scan benchmark](scans.md#degraded-scan-benchmark) |
| Open resistor pin | All eleven conditions withhold the draft. |
| Alternate RC values | The 144 DPI rotated-label fixture recovers 22 kΩ and 220 nF from pixels and exports the reference Vult after confirmation. |

[0.9.0 verification](https://github.com/mdmarinato/circuit2dsp/actions/runs/50957483678) covered Studio and plugin checks. CI passed 235 of 243 Python tests with 8 skipped (six KiCad CLI, one Lcapy and one optional chowdsp_wdf comparison). All 26 netlist cases passed. [Desktop plugin tests](https://github.com/mdmarinato/circuit2dsp/actions/runs/50957476898) passed on Linux, Windows and Intel macOS. A UTC rebuild of both archives matched all 321 tagged files and the standalone player matched the packaged Monotron page. No physical circuit measurements were taken. [Release build](https://github.com/mdmarinato/circuit2dsp/actions/runs/50958448304) · [Checksums](../downloads/v0.9.0/SHA256SUMS.txt)

[0.8.0 verification](https://github.com/mdmarinato/circuit2dsp/actions/runs/50467899977) passed 189 Python tests in CI. The three native KiCad tests skipped there passed locally with KiCad 9.0.2. All 16 example netlists passed the ngspice comparison. The extracted ZIP recorded 48 kHz audio for the low-pass, high-pass and original signals in both browser audio paths over loopback HTTP. [Desktop plugin tests](https://github.com/mdmarinato/circuit2dsp/actions/runs/50467896062) passed on Linux, Windows and Intel macOS. Physical comparisons remain open. [Release build](https://github.com/mdmarinato/circuit2dsp/actions/runs/50468650590) · [Checksums](../downloads/v0.8.0/SHA256SUMS.txt) · [VPS update](deployment.md#deploy-080)

[0.8.0-rc.1 checks](https://github.com/mdmarinato/circuit2dsp/actions/runs/50449642108) passed 189 of 192 Python tests in CI. The three tests requiring KiCad CLI were skipped there and passed locally with KiCad 9.0.2. All 16 bundled netlists passed the ngspice comparison. A separate high-pass scan matched the KiCad reference and the open-lead scan blocked export. Chromium recorded 48 kHz WAVs through both AudioWorklet and the fallback processor over loopback HTTP. Direct file navigation and physical audio devices remain unverified. [Candidate build](https://github.com/mdmarinato/circuit2dsp/actions/runs/50450467399) · [Checksums](../downloads/v0.8.0-rc.1/SHA256SUMS.txt)

[0.7.0 verification](https://github.com/mdmarinato/circuit2dsp/actions/runs/49711551699) passed 164 Python tests, Chromium checks including the worklet and 16 mobile accessibility states, and Linux plugin checks. See the [scan results](scans.md#independent-layout-recognition-baseline) and [desktop stereo tests](plugins.md#stereo-and-editor). The [release workflow](https://github.com/mdmarinato/circuit2dsp/actions/runs/49712697830) checks the tag and packages both downloads. A local update rehearsal verified the editor and audio assets and restored 0.6.0 after a forced failure. Hardware comparisons remain paused.

[0.6.0 verification](https://github.com/mdmarinato/circuit2dsp/actions/runs/49690999444) passed 157 Python tests, the Chromium Studio checks and three Linux plugin formats. The Studio checks exercise the music panel at 320 px, WAV recording, simulated audio and MIDI input, the reviewed 0.5 V divider and a germanium RC ramp. A local rerun of the [handwriting checks](recognition.md#dc-comparison-with-ngspice) again passed 114 DC views with reviewed fields. Original photographs retained 19 of 28 correct value hints and 9 of 10 correct source directions. The remaining hints were unresolved. [Release build](https://github.com/mdmarinato/circuit2dsp/actions/runs/49692465449) · [Checksums](../downloads/v0.6.0/SHA256SUMS.txt) · [VPS update](deployment.md#deploy-060)

[0.5.0 verification](https://github.com/mdmarinato/circuit2dsp/actions/runs/49640353159) passed 149 Python tests and the Chromium Studio checks. The deployment test loaded the Monotron reference, inspected a synthetic voltage divider and exported a 0.5 V response through the prefixed service. The [handwriting results](recognition.md#dc-comparison-with-ngspice) separate suggestions from reviewed inputs. The [15 Monotron probes](references.md#monotron-scope) exercise compiled behavior. Paired hardware validation remains open. [Release build](https://github.com/mdmarinato/circuit2dsp/actions/runs/49642691618) · [Checksums](../downloads/v0.5.0/SHA256SUMS.txt) · [VPS update](deployment.md#deploy-050)

[0.4.1 verification](https://github.com/mdmarinato/circuit2dsp/actions/runs/49476196065) passed 98 Python tests and the Chromium Studio checks. The [independent scan set](scans.md#independent-layout-recognition-baseline) yielded 2/12 exact exports with OCR and 12/12 with supplied labels. All six negative controls stayed blocked. The four additional layouts recovered 16/16 fields. [Input aliasing](#studio-input-aliasing) measures stimulus quality separately. [Release build](https://github.com/mdmarinato/circuit2dsp/actions/runs/49477336232) · [Published checksums](../downloads/v0.4.1/SHA256SUMS.txt)

[Release 0.4.0](https://github.com/mdmarinato/circuit2dsp/actions/runs/49461588496) passed 96 Python tests and the Chromium checks for Studio import, review, compilation, audition and export. The fixtures cover specific RC layouts. Performance on arbitrary scanned pages remains unmeasured.

### Diode networks

Try [Symmetric diode clipper](../examples/diode_clipper.cir) or [Schottky bypass](../examples/diode_bridge_arm.cir) under **Wave shaping**. The first limits both polarities. In the second, the junction bypasses a resistor between two signal nodes on positive swings. **Measurements** plots the selected probe against input voltage. **Validation** always checks OUT.

The static junction law is `I = Is × (exp(Vak / (n × VT)) − 1)` at 27 °C. The generic `DSI` model uses Is = 1 pA and n = 1. The generic `DSCHOTTKY` model uses Is = 100 nA and n = 1.05. The generic germanium approximation `DGE` uses Is = 2 µA and n = 1.3. The red LED approximation `DRED` uses Is = 10⁻¹⁸ A and n = 2. All four models omit junction capacitance, series resistance, reverse breakdown and hardware calibration.

The CLI also supports a ladder with two grounded diode shunts. Connect IN to the first node and that node to OUT. Each connection can use a resistor, a capacitor or both in parallel. Resistive loads to ground are optional when the linear network remains damped. Use up to four DSI, DRED or DSCHOTTKY junctions across the two nodes. OUT current balance determines the upstream voltage at each bisection step. [Tests](../tests/test_diodes.py) check 201 DC points and 480 audio samples against ngspice on resistive ladders. DGE stays disabled in ladders after a reverse-biased case exceeded the 10 µV limit at 22.8 µV.

For a single port, use fixed resistors from 1 Ω to 1 MΩ, optional fixed capacitors and up to four junctions sharing a single pair of nodes. Either polarity is allowed. The linear network must be solvable with the diodes removed. The diode voltage must respond to IN and the junction current must affect OUT. The solver reduces the linear branches to a Thevenin source at that pair and solves its monotonic current balance by bisection. The passive network size limits below also apply.

Studio compares 201 browser and compiled Vult outputs from −1 to +1 V with a 1 µV peak error limit. For matching nominal circuits, it also checks nine stored ngspice DC samples within 10 µV. Changing resistance invalidates the matching reference. The linear impulse and AC listening comparisons do not apply.

With capacitors, the 201 values are a transient ramp from rest at 48 kHz. The solver applies the diode correction to every capacitor before updating history. Studio checks the ramp against compiled Vult. The memoryless DC reference is disabled. A [current balance regression](../tests/test_diodes.py) checks a 1 kΩ, 10 nF germanium clipper to 1 nA per sample.

[Play music](controls.md#play-music) uses 2× oversampling for diode circuits including capacitive histories, NPN drive, analog logic and the two nonlinear mix effects. Two 15-tap half-band filters add seven samples of delay, matched on the dry path. The [browser regression](../scripts/check_music.cjs) sends a 10 kHz sine through `tanh(3x)` at 48 kHz. The folded 18 kHz component drops from 0.284 to 0.029 while the fundamental changes from 1.207 to 1.217. This measures that stimulus and filter only. Other paths, voltage validation and Vult exports stay at 48 kHz. Nonlinear models can still alias.

For resistive networks, the [CLI](build.md#experimental-cli-validation) checks the full DC sweep and 480 transient samples at 48 kHz against ngspice. Each sample must agree within 10 µV. The stimulus is a 1 kHz, 1 V peak sine with linear interpolation between SPICE input samples. The maximum absolute error across both checks was 0.16 µV or less for the symmetric example and 1.13 µV or less for the bypass. Reversing only the bypass diode in the compiled model produced errors above 0.2 V in both checks.

### Reactive diode comparison

For a single diode port or a two-shunt ladder with external capacitors, the CLI compares compiled Vult and ngspice at OUT under the same 27 °C junction law. Both start from rest for each 480-sample run at 48 kHz. The ngspice source connects input samples with straight lines and takes steps of at most 1/32 of a sample. Measurements use the original timestamps without shifting or fitting gain.

- **Sine burst** uses eight periods at 1 kHz and 1 V peak.
- **Bipolar ramp** visits 0, +1, +1, −1, −1 and 0 V at sample indices 0, 48, 144, 240, 336 and 384.

Both inputs end in 96 silent samples to test capacitor discharge. Each run must stay within 5 mV peak error, 1 mV RMS error and 1% RMS error relative to the reference RMS. These are project acceptance limits for the discrete approximation. A silent or incomplete reference cannot verify a model. Check `measurement.runs` for each peak, sample index and release error. The tests cover [shunt capacitance](../examples/diode_rc_clipper.cir) and [series coupling](../examples/diode_ac_coupled.cir). A 1 kΩ, 10 nF DGE clipper meets the sample current balance check but misses the burst tolerance, so automatic export is withheld. The checks do not establish hardware equivalence.

A two-shunt ladder can have [grounded capacitors](../examples/diode_rc_ladder.cir) or a [bridge capacitor](../examples/diode_bridge_ladder.cir) between the diode nodes. An input capacitor stores the voltage difference between IN and the first shunt. The solver includes the signed history plus the current input in its search range. The CLI rejects direct IN-to-OUT branches and undamped linear states, including a bridge with capacitors from both nodes to ground. Studio's interactive diode editor still requires one port.

The [input coupling test](../tests/test_diodes.py) replaces R1 in the grounded ladder with 220 nF and removes C1. Peak errors at OUT were 1.48 mV for the burst and 0.18 mV for the ramp. Moving the 47 nF capacitor from OUT–ground to the bridge raised burst RMS error to 1.21 mV, blocking export.

### Passive network export

After checking the specialized models, the converter can solve connected networks of fixed resistors, inductors and capacitors by stamping each branch into a nodal matrix. It solves for the node voltages as functions of IN and the reactive states, then emits a 48 kHz trapezoidal update. This path supports up to 32 branches, 12 unknown node voltages and 12 reactive states. It rejects open terminals, disconnected networks, ill-conditioned matrices and undamped or redundant states. The limits apply to this exporter, independently of scan recognition. The connectivity diagnostic names missing ports and the specific nets with open terminals or no driven path. Sharing only ground does not count as a driven path. This is a supported-export check, not a diagnosis of the physical circuit.

The linear [Vult generator](../circuit2dsp/passive.py) reuses the solved OUT voltage when a capacitor or inductor connects OUT to ground. Its signed voltage is already available. Floating branches retain their own matrix rows. All next states are computed before writing any history. Only exact zero coefficients are dropped. This reduces the parallel resonator from nine to four multiplications in the emitted source. The [tests](../tests/test_passive_network.py) check all four orientations, the floating RC bridge and an incorrect voltage factor. Source operation counts do not measure runtime.

The [CLI comparison](build.md#experimental-cli-validation) checks a resistive divider, an RC bridge, a loaded RL filter and a parallel RLC resonator. Reversing the branch directions and ordering preserves the measured responses. Changing only the Vult bridge capacitor from 47 nF to 68 nF fails the comparison. Studio uses stored SPICE points for matching library configurations and reports the comparison scope for uploads.

### Series RLC output models

The exporter verifies one resistor, one inductor, and one capacitor on a single path from IN through OUT to ground. It computes the transfer function as the impedance from OUT to ground divided by the total series impedance and applies the bilinear transform at 48 kHz. Series RLC band-pass and high-pass are available in the Studio picker and as text netlists. [Band-pass netlist](../examples/series_rlc_band_pass.cir) · [High-pass netlist](../examples/series_rlc_high_pass.cir)

The Studio verification compares the compiled Vult impulse with its browser solver and compares gain and phase with ngspice at five bilinear-mapped frequencies from 125 Hz to 12 kHz. The tests cover 300 Ω, 100 nF, and both 100 mH and 200 mH. They also check DC gain, audition, and download through Workbench.

## Circuit record and audio comparison

The BMC011 view renders the existing catalog record as three independent evidence axes and downloads a JSON projection. The record includes the original schematic revision and fingerprint, hashes for the returned netlist and Vult, and the same stimulus shown next to the generated audio. Scan import hashes the matched netlist returned by the service.

The [Studio comparison tools](#compare) use active circuit settings or selected captures. The hardware mode requires a local WAV and manual alignment. [Physical capture and assistive testing](testing.md#physical-and-assistive-validation-for-circuit2dsp)

## NPN differential drive

In **NPN differential drive**, select **Collector difference** and raise **Each emitter** from 0 to 100 Ω. Equal resistors reduce the small-signal slope. **Current gain β** sets both transistors to the same forward gain. Ideal ignores base current. The exported Vult uses the selected settings and probe. The downloadable SPICE file retains the original operating point.

The model solves `Vin = 2 Vt z + Itail Re tanh(z)` for the matched pair, then multiplies the current difference by `β / (1 + β)` for finite gain. The extra transient cases exercise β of 50, 100, 200 and 400 with 0, 100, 470 and 220 Ω respectively. The largest OUT peak error in those four 960-sample simulations was 7.4 µV at 48 kHz. The collector difference is measured halfway through each input hold, before limiting. OUT is measured at the end of each hold. Studio warns when the product of tail current and load reaches 11 V on the 12 V supply. The approximation assumes forward-active transistors. Large loads and tail currents can exhaust collector headroom. The model does not predict saturation, mismatch, Early effect or junction capacitance.

Run `python scripts/check_drive.py` with the development dependencies. The test covers 0.5 mA at 10 °C, 1 mA at 27 °C and 1.5 mA at 45 °C. The [SPICE deck](../examples/differential_drive.sp) models a matched pair with a common tail current, finite gain, ±5 V clipping and an RC load. The [Vult model](../web/references/differential_drive.vult) uses the differential transfer and a single pole. This example does not establish arbitrary transistor import, amplifier slew rate or physical device accuracy.

Compare OUT over 960 samples at 48 kHz with a held 110 Hz sine. Local peak errors were 3.52 µV at 10 mV peak with gain 2 and 73.5 µV at 250 mV peak with gain 3. The [Ubuntu 24.04 check](https://github.com/mdmarinato/circuit2dsp/actions/runs/49461430950) measured 3.59 µV and 78.23 µV respectively. The regression requires less than 5 mV peak error and both clipping limits in the second run.

## Live capture comparison

In **Validation**, select the same probe and settings used for the recording. Enter volts per full scale and the leading delay in samples. Select a mono 48 kHz WAV up to 24 MB. Studio compares two seconds starting after the delay to a fresh Vult run. The report records RMS, peak and signed DC error in volts. A change of settings invalidates the result. Match stimulus, phase, DC coupling and calibration before interpreting errors. A synthetic WAV round trip tests decoding and arithmetic only. No physical device has been verified by that test.

## Studio input aliasing

Studio uses PolyBLEP to smooth sawtooth and square edges in the interactive solver, live references and comparison WAVs. For physical comparisons regenerate the input WAV and record a new paired output. Older sawtooth and square captures used different edges. JSON evidence identifies the new inputs with `edge_smoothing`.

The Chromium regression measures the input before the circuit at 48 kHz. A 480-sample window contains exactly 31 cycles at 3100 Hz. Subtract the power in the expected harmonics below Nyquist (odd only for square) from mean square and compare with the unsmoothed waveform. Require over 6 dB less residual power, fundamental amplitude within 2% of baseline and agreement with the quantized comparison input within one normalized PCM step.

The measured reductions were 15.45 dB for sawtooth and 17.43 dB for square. Smoothing also attenuates some upper harmonics. These results describe one stimulus frequency. Nonlinear stages can still generate aliases. Neither the Vult circuit models nor hardware validation changed.
