# Physical and assistive validation for Circuit2DSP

[Circuit2DSP](../README.md) · [Documentation](README.md)

## Choose an automated check

Follow the [build guide](build.md) first. Run the smallest relevant checks while editing, then run `make verify` for the full suite.

| Command | Coverage |
| --- | --- |
| `make scan-check` | Independent RC layouts, degraded scans, reviewed values and broken connections |
| `make fidelity-report` | Analytical RC responses, compiled Vult, ngspice and a resistance mutation |
| `make catalog-check` | Catalog conversions, reviewed models, library consistency, examples and standalone player |
| `make studio-check` | Browser playback, recording, keyboard navigation, accessibility and uploads |
| `make audio-check` | Catalog and Studio checks together |
| `make unit-tests` | Full Python test discovery |

Combine targets in one invocation to share setup. For example, `make unit-tests audio-check` prepares the Monotron reference and crop once. To investigate one scan report, use `make recognition-report` or `make degraded-report`.

Local runs are serial by default. CI uses `make --jobs=3 --output-sync=target --keep-going verify` with GNU Make. Logs stay grouped by target. If one check fails, independent checks can still finish and the overall command fails. Look for the four JSON reports in `build/` locally or the `verification-reports` artifact on GitHub. Keep custom report paths distinct.

## BMC011 paired capture

Pin wiring, simulation, the exact manual, and compatible scans have reproducible checks. The record keeps Hardware pending until a paired capture documents the stimulus, output, and settings. Public demos provide listening context. [BMC011 evidence](bmc011.md#bmc011-wave-animator)

1. Use a physical unit and an interface rated for the measured input and output voltages. Follow the power requirements for the board revision. Record revision, supply, output, control positions, and load. Measure interface loopback level and noise.
2. Capture input and output simultaneously. To reproduce the example, use a 110 Hz sine at 3 V peak **at the module**, nominal control settings, and at least 4 seconds of usable audio at 48 kHz. For other conditions, record them and render the model accordingly.
3. Document calibration, gain, offset, and alignment. Compare calibrated output in volts. Use waveform, spectrum, and LFO metrics when supported by the signals. Keep listening gain separate. Save file hashes and the model version.
4. Add the trial and its limits to the circuit record. The [Studio WAV tool](validation.md#compare) is limited to supported linear models. Preserve the complete BMC011 recording and analyze it separately.

## Monotron Delay complete circuit

The Studio and Chromium/ngspice suite reproduce the R71/C21/R73 audit and open-wire control. Full validation starts with a reviewed netlist for each block. Record components, supplies, controls, interconnections, and initial conditions. Check oscillator, modulation, filter, delay, and output against suitable references before checking the complete chain. A physical trial needs a unit, captured input and output, and documented settings. POC 00 remains a behavioral player. [Monotron scope](references.md#monotron-scope)

## Device and screen reader checks

Run `python scripts/check_studio.py` after installing the test dependencies. Chromium and axe-core 4.10.3 check 16 states at 320 px, including the library, oscillator, switched ladder and scan review. Keyboard tests exercise the load switch, capacitor selector and navigation to unresolved fields. [Studio audit](#studio-upload-audit)

On a physical device, test file selection and coordinate review with the on-screen keyboard, touch, zoom, and orientation changes. Repeat with VoiceOver or TalkBack and record focus, control names, and announcements during import, review, and export. Include the device, version, and reproduction steps.

## Studio upload audit

The AC review check uploads a hand-drawn divider at 320 px. It verifies a 0.5 V output for two 100 Ω resistors driven by 1 V at 1 kHz and 0°, checks keyboard access and axe findings, and reads both downloads. Missing confirmation, stale pins and an incorrect file digest must fail. Editing a field removes export access. A second drawing with a broken wire keeps the form blocked.

The initial audit used Chromium 156.0.8078.79 with the Python service at 320, 390, 768, and 1280 px. It covered the default example, a vector RC PDF, and an open-pin high-pass scan. The upload control was activated by keyboard and Playwright supplied the fixtures.

| Finding | Observation | Fix |
| --- | --- | --- |
| Overflow at 320 px | The example picker increased the scrollable width to 345 px. Other tested viewports matched their expected widths. | Constrain the picker and review report field. The Studio test checks reflow with review open and closed. |
| Review action far from the upload message | The scan needed review while focus stayed at the upload control. The review section opened with Enter after it received focus. | Place **Open Manual review** beside the status and move focus to the review section on activation. |
| Pointer-only probe | SVG nodes required a click. | Provide a native node selector and keyboard selection in the diagram, synchronized with pointer selection. |
| Oscilloscope overlap | The canvas was positioned over the diagram. | Place the scope below the diagram and label both signals. |

### Prototype integration

The [Studio](../web/circuit-studio.html) incorporates the graphite palette, visible focus, higher contrast for selected controls, and accessible tabs navigated with arrow keys, Home, and End. The diagram provides a text description of connections. Select a node in the diagram with an arrow key and Enter or Space. One node is in the Tab order, and the native picker provides an equivalent interaction.

The upload panel identifies the file, checks the 10 MB limit and incompatible formats, and offers actions based on the result. It shows indeterminate progress while the service is processing. The browser aborts canceled requests and ignores stale responses. Processing already started on the server can continue. The scan form accepts typed coordinates for the region and anchors.

Chromium coverage includes keyboard activation, upload cancellation, oversized and incompatible files, direct access to review, and reflow at 320 px. The required axe run covers the initial Studio, active comparison, manual review, unresolved scan value, BMC011 record, library dialog, oscillator outputs and switched RC ladder. Physical-device touch, camera capture, screen readers, 400% zoom, and remaining WCAG criteria need separate evaluation. [Assistive testing protocol](#physical-and-assistive-validation-for-circuit2dsp)

In a scan review with an unresolved value, **Go to next label** focuses the first incomplete or invalid field and the status names it. Repeated OCR readings for the same coordinates share an inspection button. The Chromium test checks keyboard focus, narrow-screen reflow, and the export gate after an edit. The axe check covers the proposal form with an unresolved value and its touch targets.
