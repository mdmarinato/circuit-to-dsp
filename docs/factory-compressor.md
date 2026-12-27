# Feed-forward compressor factory pilot

This pilot recognizes a six-component, mono **behavioral** SPICE circuit:
full-wave rectifier, separate charge/discharge currents, detector capacitor,
hard-knee gain law, and multiplication by the original signed input. It
checks net incidence, current directions, and exact supported mathematical
forms rather than matching a filename. Reordering components or consistently
renaming nodes does not change the generated model. Spaces and tabs around
assignments, operators and arguments also preserve the model, with function
names still immediately followed by their opening parenthesis. The parser
does not join split numeric or node tokens. Extra components,
expressions, arbitrary SPICE commands and unsupported ranges are rejected.

```sh
python -m circuit2vult.compressor_factory \
  fixtures/factory/feedforward-compressor.cir compressor.c
cc -std=c99 -Wall -Wextra -Werror -shared -fPIC compressor.c -lm -o compressor.so
python scripts/check_factory_compressor.py
```

The reference netlist encodes a 10 ms attack, an 80 ms release, a 0.25 V
threshold in the rectified detector domain, and a 4:1 steady-state ratio above
the hard knee. There is no makeup gain, lookahead, stereo linking, optical
cell, saturation stage, or calibrated dBFS mapping. The exact time constants
are detector parameters, not claims about a particular level-dependent optical
hardware unit.

The generated compressor emits the causal sample at time n/fs using the
detector state already accumulated at n/fs. It then advances the state under a
constant held input using the exact exponential solution of the RC equation.
No allocation or external command runs in the sample callback. Initialize per
instance and sample rate, and reset the detector explicitly. Inputs are voltages.
The test compares generated C against an independent ngspice run of the owned
fixture, with the same held input; held samples are interpolated to SPICE
using a 1 ns transition and a maximum integration step reduced for convergence.
The SPICE test is a development oracle only; the converter does not execute
an uploaded netlist.

In server-backed Studio, choose **Convert circuit** and upload the reference
`.cir`. The panel shows the generated parameters and offers two versions of
the same built-in burst sequence: dry and processed without makeup gain.
They use the same amplitude scale.
Use **Dry** or **Processed** in the comparison controls to switch at the
same playback position, without changing levels. If playback is paused,
switching keeps it paused. **Try your own WAV** accepts mono or stereo PCM16
at 44.1, 48, or 96 kHz up to 30 seconds and keeps the recording in the browser. There is
no resampling, normalization, implicit upload, or C execution.
Stereo WAV audition processes each channel independently (no linked gain).
The C99 export is unchanged. The dry
download is the original file, including metadata; the processed download is
a new PCM WAV. The render maps signed samples to DSP inputs as PCM / 32768,
starts with a fresh envelope and quantizes back at the same scale.
**Use test signal** restores the demo. A rejected file leaves the preceding
audio pair available. Separate players prevent overlap but are not
sample-synchronized. The conversion record binds the two WAVs, original
circuit, and generated C. The application neither executes uploaded SPICE
directives nor renders arbitrary compressor schematics.

An optical model is a separate release gate and requires measured dynamic
behavior; an LA-2A-like curve is not inferred by recognizing these six blocks.

## Authored KiCad XML fixture

The [KiCad schematic](../fixtures/kicad/feedforward_compressor.kicad_sch)
declares the same behavioral model and names the explicit input,
output and return contacts. The positive and negative pins of each
behavioral source carry that source's output voltage or current; the
rectifier and signed output expressions refer to the declared input
by name.

To preview it, export **KiCad XML** locally and choose the resulting file
with **Convert circuit** in server-backed Studio:

```sh
kicad-cli sch export netlist --format kicadxml --output compressor.xml \
  fixtures/kicad/feedforward_compressor.kicad_sch
```

The recognized family must have the declared pin roles and supported
feed-forward topology. It produces the same built-in dry/processed WAVs
and C99 as the matching text circuit. The conversion record separately
hashes the supplied XML and recognized bounded netlist and records their
port bindings. The server invokes neither KiCad nor a simulator. The
record applies only to the exported XML, not to original schematic
directives that are absent from that export. This is still a behavioral
mono model, not a general compressor schematic importer or optical
hardware emulation.

## Local CLAP and VST3

With the [pinned DPF checkout](plugins.md), build the recognized Studio
netlist or the original feed-forward fixture. This creates a separate
mono CLAP and VST3 effect; it does not run a simulator or compile custom C.

```sh
python3 scripts/build_plugin.py --compressor --dpf build/dpf   --output build/compressor recognized-compressor.cir
```

The wrapper processes 48 kHz audio and passes other rates through
unchanged. Each activation resets the detector. The source fixes
attack, release, threshold and ratio. Automatable **Wet** ranges from
0 to 1 and **Input gain** and **Output gain** from 0 to 2. All default
to 1, with no automatic makeup or normalization. The wrapper bounds
the final 48 kHz samples to ±1. The build record binds the netlist
and generated C99 digests.

A local Linux check builds both formats from the supplied netlist,
compares 96,000 frames against separately compiled Studio C99, and
checks attack/recovery, restart, block partitions, gain controls and
bypass at 44.1 and 96 kHz. Run it with the [test-host dependencies](plugins.md):

```sh
python3 scripts/check_compressor_plugin.py --source recognized-compressor.cir   --dpf build/dpf --out build/compressor-check
```

This is a local CLAP loader and Pedalboard VST3 result, not physical
hardware, commercial-model parity or validation in a DAW.

### Text formatting regression

The authored spacing variant is checked against the compact reference
without generating previews. At 48 kHz, a 2,400-sample held-input transition
produced identical detector and output samples in independent ngspice runs,
and both inputs produced identical C99. The two Studio graph routes both
dispatch the literal original bytes to the compressor compiler. Split
function names, a space before a function's opening parenthesis, split
values, directives and other non-grammar constructs remain unsupported.
The variant is not an external compressor qualification.

## Detector retrigger holdout

Run `python -m scripts.check_compressor_retrigger` for an independent
matched-ZOH ngspice comparison of the authored model at 44.1, 48 and 96 kHz.
The test uses a new sequence of fixed voltage steps, not the earlier burst
sequence. After the +0.92 V plateau, −0.09 V starts release. A new +0.36 V
step occurs while the detector is still near 0.653 V, so it must keep
releasing. Only the next strong step, −0.88 V, exceeds its residual voltage
and restarts attack.

The C99 detector agreed with the native reference within 0.046 µV;
the largest OUT error was 3.848 µV. Native refinement was below 0.147 µV
at OUT. Choosing attack from an input up-edge alone instead of the relation
between rectified input and detector voltage missed by at least 165.77 mV
during the medium plateau. The error bounds remained at 200 µV for the
envelope and 300 µV for OUT, with native refinement bounds of 50/75 µV.
Unequal block sizes and complete polarity reversal left the detector
identical, with the expected reversal of OUT. No fitting or time shift.

This is numeric evidence for one held-voltage sequence on the authored
feed-forward model. It is not an external sidechain port, hardware
qualification, audio audition, cross-DAW verification, or proof of a
different compressor circuit.
