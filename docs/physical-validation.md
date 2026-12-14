# Physical and assistive validation for Circuit2DSP

## BMC011 paired capture

Pin wiring, simulation, the exact manual, and compatible scans have reproducible checks. The record keeps Hardware pending until a paired capture documents the stimulus, output, and settings. Public demos provide listening context. [BMC011 evidence](../database/circuits/bmc011/README.md)

1. Use a physical unit and an interface rated for the measured input and output voltages. Follow the power requirements for the board revision. Record revision, supply, output, control positions, and load. Measure interface loopback level and noise.
2. Capture input and output simultaneously. To reproduce the example, use a 110 Hz sine at 3 V peak **at the module**, nominal control settings, and at least 4 seconds of usable audio at 48 kHz. For other conditions, record them and render the model accordingly.
3. Document calibration, gain, offset, and alignment. Compare calibrated output in volts. Use waveform, spectrum, and LFO metrics when supported by the signals. Keep listening gain separate. Save file hashes and the model version.
4. Add the trial and its limits to the circuit record. The [Studio WAV tool](studio.md#compare) is limited to supported linear models. Preserve the complete BMC011 recording and analyze it separately.

## Monotron Delay complete circuit

The Studio and Chromium/ngspice suite reproduce the R71/C21/R73 audit and open-wire control. Full validation starts with a reviewed netlist for each block. Record components, supplies, controls, interconnections, and initial conditions. Check oscillator, modulation, filter, delay, and output against suitable references before checking the complete chain. A physical trial needs a unit, captured input and output, and documented settings. POC 00 remains a behavioral player. [Monotron scope](project.md#monotron-scope)

## Device and screen reader checks

The Chromium suite has an optional axe test for the Studio, A/B panel, scan review, a proposal with an unresolved value, and BMC011 record at 320 px. Run `AXE_CORE=/path/to/axe.min.js python scripts/check_studio.py` with axe-core 4.10.3 and the test dependencies. Automated coverage also includes keyboard navigation to the next invalid proposal field. [Studio audit](audit/studio-upload.md)

On a physical device, test file selection and coordinate review with the on-screen keyboard, touch, zoom, and orientation changes. Repeat with VoiceOver or TalkBack and record focus, control names, and announcements during import, review, and export. Include the device, version, and reproduction steps.
