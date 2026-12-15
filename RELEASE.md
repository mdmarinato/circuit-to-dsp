# Circuit2DSP 0.3.2

By **mdmarinato**

## From schematic to sound

Open **Circuit library** and search for a circuit by name, category or designer. Select RC low-pass, start playback and move the probe to hear another node. Change a component value, compare the original and modified signals, then export the Vult source.

## Changes since 0.3.1

- All 11 library entries open in the same workspace. Switch between the two oscillator outputs or play the Wave Animator without leaving Studio. The Inspector shows validation evidence for the selected model.
- Studio brings the circuit library, Inspector, audio comparison and test history into one workspace. Export a session report before reloading the page.
- The BMC011 Wave Animator and Falstad relaxation oscillator provide worked examples. Their models apply to those specific circuits.
- Editable parts share sliders, presets and reset buttons. The RC ladder with potentiometer exports an adjustable Vult model. Its nominal response includes five ngspice measurements.
- Both RC ladders include an output capacitor selector and a 22 kΩ load switch. The diagram, validation and exported code follow the connected parts.
- Keyboard and narrow-screen checks cover the library and signal controls.
- Scan review can recover more small, shifted and rotated labels. Inspect uncertain values and connections before exporting a reviewed circuit.
- The circuit library displays the Studio version and links to its release. Documentation links now point to the Circuit2DSP repository.

## Verification limits

Nine circuits include ngspice measurements for 15 configurations. A comparison with compiled Vult checks the software implementation. Hardware validation requires calibrated recordings from the physical circuit. An incomplete scan may still need manual review.

## Downloads

Download all three assets into one directory and run `sha256sum -c SHA256SUMS.txt` before extracting the archive.

- `circuit2dsp-0.3.2.tar.gz` contains the source, examples, tests and setup instructions.
- `poc-00.html` opens the standalone Monotron Delay behavioral player.
- `SHA256SUMS.txt` lists the hashes of both files.

The hosted Studio is deployed separately. Existing CLI paths and the legacy Freeforge route retain the name `circuit2vult`.
